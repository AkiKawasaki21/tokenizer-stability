# Related work and scope

The main comparison estimates how far a known source shift moves a fixed number of continuation rules beyond a paired same-source replacement. The work connects studies of tokenizer training, rule stability and data inference.

## Training data and stability

- [S. Zhang et al., AMTA 2022](https://aclanthology.org/2022.amta-research.8/) vary the language balance of tokenizer training and measure translation quality. Here the outcome is a change in learned operations.
- [Reddy et al., 2025, §2.3](https://arxiv.org/html/2502.20273v4) compare vocabularies and the actual tokens produced on evaluation data as the training corpus grows. Their weighted comparisons motivate checking whether displaced rules are heavily used. Our training-byte budget stays fixed within a protocol.
- [Webber, Moffat and Zobel, 2010, §4.1](https://www.codalism.com/research/papers/wmz10_tois.pdf#page=15) describe average overlap. On equal-length lists of unique rules our nested-prefix distance is one minus average overlap. For unequal lengths, the shorter list stays exhausted and the denominator grows to the longer length.
- [Purason et al., Findings of EACL 2026](https://aclanthology.org/2026.findings-eacl.341/) study continued BPE and vocabulary adaptation. [Their Table 3](https://arxiv.org/html/2512.03989v2) counts added tokens that are never emitted in held-out text. The supplementary analysis measures final emissions as well as literal presence.

## Cross-space tokenization and regularization

- [Liu et al., COLM 2025](https://arxiv.org/html/2503.13423v3) introduce SuperBPE and discuss long duplicated strings and a four-word bound. Our trainer simplifies the pretokenization rules, caps byte strings by the number of nonempty runs and operates at a much smaller scale.
- [Schmidt, Tanner and Pinter, COLM 2026](https://proceedings.colm.cc/paper_files/paper/2026/file/9976bbdaeac9c2ffc9882a88af191098-Paper-Conference.pdf) study faster superword tokenizer training. Our tests target agreement with a full recount. We make no throughput claim.
- [Tănase and Pelican, TACL 2026](https://aclanthology.org/2026.tacl-1.80/) develop a cross-boundary curriculum with association-guided selection and multilingual script handling. We compare two eligibility policies using the same greedy count rule.
- [Chizhov et al., ACL 2026](https://aclanthology.org/2026.acl-long.1812/) use source attribution and merge skipping in code tokenizers. Guard5 counts short windows, which can belong to the same source file. The support screen adapts an existing idea.
- [Provilkov et al., ACL 2020](https://aclanthology.org/2020.acl-main.170/) randomize segmentation. Rand4 randomizes selection during training and uses deterministic encoding.
- [Sawada and Goyal, EMNLP 2025](https://aclanthology.org/2025.emnlp-main.1775/) examine encoding without an explicit merge list. Here the merge lists provide a convenient record of how training decisions change.

## Inverse questions

- [Hayase et al., NeurIPS 2024](https://arxiv.org/html/2407.16607v4) combine ordered merge histories with category samples to estimate source proportions. Their controlled experiment uses whitespace splitting and digit restrictions. Forward displacement alone cannot establish mixture recovery.
- [Tong et al., USENIX Security 2026](https://www.usenix.org/conference/usenixsecurity26/presentation/tong) study membership. [Section 5.4](https://arxiv.org/html/2510.05699v4#S5.SS4) tests a post-training low-count filter and a randomized merge rule using exponentiated counts. Floor6 instead screens pair counts during training. Rand4 samples uniformly among up to four eligible pairs.
- [Q. Zhang et al., EMNLP 2025](https://aclanthology.org/2025.emnlp-main.1327/) link token semantics and IDs to source content. Our public tokenizer audit counts structural patterns only.
- [Q. Zhang et al., Findings of EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1021/) study token-level estimates from vocabulary metadata and their aggregation. Our study measures differences between known interventions.

## Search limits

A targeted literature check updated 24 December 2026 covered arXiv titles and full text, ACL Anthology, publisher and conference proceedings, project pages and public release documentation. Search terms combined SuperBPE, superword and cross-boundary tokenization with mixture inference, training data, membership, vocabulary overlap, stability, source ratios and merge ranks.

The search did not identify a study evaluating aggregate mixture recovery specifically from the SuperBPE continuation in isolation. This search was non-exhaustive. The project does not answer that inverse question or claim priority for the forward comparison. A next experiment could prespecify the matching rule and measure frequency-weighted survival on new repositories and book collections.
