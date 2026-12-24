// Independent byte BPE for the replication. Token IDs are local to one lineage.
// Normalize whitespace in Python before passing records to the byte engine.
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <algorithm>
#include <cstdint>
#include <queue>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace py = pybind11;
using std::string;
using std::vector;
using Key = std::uint64_t;
static Key key(int a, int b) { return (Key(a) << 32) | unsigned(b); }
static int first(Key p) { return int(p >> 32); }
static int second(Key p) { return int(unsigned(p)); }

struct Rows {
    vector<string> tokens;
    vector<vector<int>> data;
    Rows() = default;
    explicit Rows(const vector<py::bytes>& records) {
        for (int i = 0; i < 256; ++i) tokens.emplace_back(1, char(i));
        for (const auto& r : records) {
            auto& row = data.emplace_back();
            for (unsigned char c : string(r)) row.push_back(c);
        }
    }
    py::list unpack() const {
        py::list out;
        for (const auto& row : data) {
            py::tuple t(row.size());
            for (size_t j = 0; j < row.size(); ++j) t[j] = py::bytes(tokens[row[j]]);
            out.append(t);
        }
        return out;
    }
    vector<int> histogram() const {
        vector<int> counts(tokens.size());
        for (const auto& row : data)
            for (int id : row) ++counts[id];
        return counts;
    }
};

// Physical offsets stay fixed. Only the links and the left token change.
struct Node {
    int id, row, left, right;
    int bucket = -1, previous = -1, next = -1;
};
struct Graph {
    vector<Node> nodes;
    explicit Graph(const Rows& rows) {
        size_t size = 0;
        for (const auto& row : rows.data) size += row.size();
        nodes.reserve(size);
        for (int r = 0; r < int(rows.data.size()); ++r) {
            const auto& row = rows.data[r];
            for (int j = 0; j < int(row.size()); ++j) {
                int i = int(nodes.size());
                nodes.push_back({row[j], r, j ? i-1 : -1, j+1 < int(row.size()) ? i+1 : -1});
            }
        }
    }
    Key pair_at(int i) const { return key(nodes[i].id, nodes[nodes[i].right].id); }
    bool matches(int i, Key p) const {
        return nodes[i].right >= 0 && pair_at(i) == p;
    }
    void join(int i, int id) {
        int j = nodes[i].right, k = nodes[j].right;
        nodes[i].id = id;
        nodes[i].right = k;
        if (k >= 0) nodes[k].left = i;
        nodes[j].id = nodes[j].right = -1;
    }
};

struct Stage {
    vector<string> tokens;
    vector<Key> pairs;
    vector<int> counts;

    py::list rules() const {
        py::list out;
        for (Key p : pairs)
            out.append(py::make_tuple(py::bytes(tokens[first(p)]), py::bytes(tokens[second(p)])));
        return out;
    }

    Rows encode(const Rows& input) const {
        const int base = int(input.tokens.size());
        if (input.tokens.size() + pairs.size() != tokens.size() ||
            !std::equal(input.tokens.begin(), input.tokens.end(), tokens.begin()))
            throw std::invalid_argument("Wrong prefix for this continuation");
        Graph g(input);
        std::unordered_map<Key, int> rank;
        vector<vector<int>> pending(pairs.size());
        for (int r = 0; r < int(pairs.size()); ++r) rank.emplace(pairs[r], r);
        auto propose = [&](int i) {
            if (i < 0 || g.nodes[i].right < 0) return;
            auto it = rank.find(g.pair_at(i));
            if (it != rank.end()) pending[it->second].push_back(i);
        };
        for (int i = 0; i < int(g.nodes.size()); ++i) propose(i);
        // New adjacent pairs always contain a fresh ID, hence have a later rank.
        for (int r = 0; r < int(pairs.size()); ++r) {
            auto& positions = pending[r];
            std::sort(positions.begin(), positions.end());
            for (int i : positions) {
                if (!g.matches(i, pairs[r])) continue;
                g.join(i, base + r);
                propose(g.nodes[i].left);
                propose(i);
            }
        }
        Rows out;
        out.tokens = tokens;
        out.data.resize(input.data.size());
        for (const auto& n : g.nodes)
            if (n.id >= 0) out.data[n.row].push_back(n.id);
        return out;
    }
};

struct Bucket {
    Key pair;
    bool allowed, bridge;
    int head = -1, size = 0, version = 0;
    bool dirty = false;
};
struct Candidate { int size, bucket, version; Key pair; };

static int runs(const string& s) {
    int n = 0;
    bool in_run = false;
    for (char c : s) {
        if (c != ' ' && !in_run) ++n;
        in_run = c != ' ';
    }
    return n;
}

static Stage fit(const Rows& input, int budget, bool relaxed, int guard, bool reverse) {
    if (budget < 0 || guard < 0) throw std::invalid_argument("Negative parameter");
    Stage out{input.tokens, {}, {}};
    Graph g(input);
    auto& v = g.nodes;
    auto& t = out.tokens;
    std::unordered_map<Key, int> lookup;
    lookup.reserve(65536);
    vector<Bucket> buckets;
    vector<int> changed, positions;
    auto lower = [&](const Candidate& a, const Candidate& b) {
        if (a.size != b.size) return a.size < b.size;
        int cmp = t[first(a.pair)].compare(t[first(b.pair)]);
        if (!cmp) cmp = t[second(a.pair)].compare(t[second(b.pair)]);
        return reverse ? cmp < 0 : cmp > 0;
    };
    std::priority_queue<Candidate, vector<Candidate>, decltype(lower)> queue(lower);
    auto dirty = [&](int id) {
        if (!buckets[id].dirty) changed.push_back(id);
        buckets[id].dirty = true;
    };
    auto insert = [&](int i) {
        if (i < 0 || v[i].right < 0) return;
        Key p = g.pair_at(i);
        auto [it, fresh] = lookup.try_emplace(p, int(buckets.size()));
        if (fresh) {
            int n = runs(t[first(p)] + t[second(p)]);
            bool ok = relaxed ? n <= 4 : t[second(p)].find(' ') == string::npos;
            buckets.push_back({p, ok, n >= 2});
        }
        int id = it->second;
        auto& b = buckets[id];
        if (!b.allowed) return;
        auto& n = v[i];
        n.bucket = id;
        n.previous = -1;
        n.next = b.head;
        if (b.head >= 0) v[b.head].previous = i;
        b.head = i;
        ++b.size;
        dirty(id);
    };
    auto remove = [&](int i) {
        if (i < 0 || v[i].bucket < 0) return;
        auto& n = v[i];
        auto& b = buckets[n.bucket];
        if (n.previous < 0) b.head = n.next;
        else v[n.previous].next = n.next;
        if (n.next >= 0) v[n.next].previous = n.previous;
        --b.size;
        dirty(n.bucket);
        n.bucket = -1;
    };
    auto flush = [&]() {
        for (int id : changed) {
            auto& b = buckets[id];
            ++b.version;
            b.dirty = false;
            if (b.size >= 2 && (!b.bridge || b.size >= guard))
                queue.push({b.size, id, b.version, b.pair});
        }
        changed.clear();
    };
    for (int i = 0; i < int(v.size()); ++i) insert(i);
    flush();
    while (int(out.pairs.size()) < budget && !queue.empty()) {
        auto c = queue.top();
        queue.pop();
        const auto& b = buckets[c.bucket];
        if (c.version != b.version) continue;
        positions.clear();
        for (int i = b.head; i >= 0; i = v[i].next) positions.push_back(i);
        std::sort(positions.begin(), positions.end());
        if (b.bridge && guard) {
            int previous = -1, support = 0;
            for (int i : positions) {
                if (v[i].row != previous) ++support;
                previous = v[i].row;
                if (support >= guard) break;
            }
            if (support < guard) continue;
        }
        out.pairs.push_back(c.pair);
        out.counts.push_back(c.size);
        int id = int(t.size());
        t.push_back(t[first(c.pair)] + t[second(c.pair)]);
        for (int i : positions) {
            if (!g.matches(i, c.pair)) continue;
            int h = v[i].left;
            remove(h);
            remove(i);
            remove(v[i].right);
            g.join(i, id);
            insert(h);
            insert(i);
        }
        flush();
    }
    if (std::unordered_set<string>(t.begin(), t.end()).size() != t.size())
        throw std::runtime_error("Nonunique rule outputs");
    return out;
}

PYBIND11_MODULE(_engine, m) {
    py::class_<Rows>(m, "Rows").def(py::init<const vector<py::bytes>&>())
        .def("unpack", &Rows::unpack).def("histogram", &Rows::histogram);
    py::class_<Stage>(m, "Stage").def("rules", &Stage::rules)
        .def_readonly("counts", &Stage::counts).def("encode", &Stage::encode);
    m.def("fit", &fit, py::arg("rows"), py::arg("budget"), py::arg("relaxed") = false,
          py::arg("guard") = 0, py::arg("reverse") = false);
}
