# clover-dict

Offline dictionary data for [Clover](https://clover.lovein.fun). `build_dict.py` combines:

- **ECDICT** (single-word entries): IPA phonetic, EN/中 definitions, POS, frequency (collins/oxford/bnc/frq), level tags (cet4/6, toefl, ielts, gre…), word-form exchange.
- **CMU Pronouncing Dictionary**: ARPABET American phonemes.
- **Tatoeba**: up to 3 short example sentences per common word.

The built database (`clover-dict.db`, ~172MB; gzipped in Releases) has tables: `entries`, `cmu`, `sentences`, `examples`.
Downloaded on demand by the Clover desktop app and sync backend.

Sources: skywind3000/ECDICT, cmusphinx/cmudict, Tatoeba (CC-BY 2.0 FR).
