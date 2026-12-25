| Scorer | Presence AUROC (macro) | Hit@3 (macro) | k=1: recall / read | k=3: recall / read | k=5: recall / read | k=10: recall / read |
|---|---|---|---|---|---|---|
| describe | 0.811 | 0.390 | 0.176 / 7.4% | 0.407 / 17.2% | 0.509 / 24.3% | 0.639 / 35.6% |
| supervised | 0.927 | 0.855 | 0.777 / 9.0% | 0.903 / 21.1% | 0.937 / 29.9% | 0.961 / 44.8% |
| word_char | 0.933 | 0.898 | 0.808 / 9.0% | 0.922 / 21.1% | 0.946 / 29.6% | 0.967 / 44.0% |
| context | 0.934 | 0.905 | 0.823 / 8.7% | 0.928 / 20.1% | 0.957 / 28.4% | 0.978 / 42.8% |

Paired difference in per-contract recall at k=3 (bootstrap over test contracts):

- describe_minus_supervised: -0.460 [-0.511, -0.412]
- word_char_minus_supervised: +0.010 [-0.019, +0.033]
- context_minus_supervised: +0.029 [+0.012, +0.047]

| Training contracts | recall@3 (mean) | min | max |
|---|---|---|---|
| 25 | 0.785 | 0.775 | 0.793 |
| 50 | 0.849 | 0.835 | 0.860 |
| 100 | 0.884 | 0.880 | 0.889 |
| 200 | 0.908 | 0.905 | 0.910 |
| 408 | 0.928 | 0.928 | 0.928 |

| Category | contracts with clause | Hit@3 describe | Hit@3 supervised | Hit@3 context |
|---|---|---|---|---|
| Governing Law | 83 | 0.482 | 1.000 | 1.000 |
| Expiration Date | 78 | 0.513 | 0.962 | 0.987 |
| Anti-Assignment | 72 | 0.708 | 1.000 | 1.000 |
| License Grant | 50 | 0.320 | 0.900 | 0.900 |
| Cap On Liability | 44 | 0.341 | 0.977 | 1.000 |
| Audit Rights | 38 | 0.526 | 0.974 | 1.000 |
| Revenue/Profit Sharing | 35 | 0.143 | 0.800 | 0.914 |
| Exclusivity | 33 | 0.061 | 0.818 | 0.939 |
| Insurance | 32 | 0.812 | 0.906 | 0.906 |
| Minimum Commitment | 32 | 0.594 | 0.750 | 0.781 |
| Post-Termination Services | 29 | 0.207 | 0.690 | 0.793 |
| Termination For Convenience | 29 | 0.241 | 1.000 | 1.000 |
| Change Of Control | 26 | 0.500 | 0.962 | 0.885 |
| Renewal Term | 26 | 0.462 | 1.000 | 1.000 |
| Covenant Not To Sue | 24 | 0.083 | 1.000 | 0.958 |
| Ip Ownership Assignment | 23 | 0.087 | 0.870 | 0.913 |
| Non-Compete | 23 | 0.261 | 0.913 | 0.957 |
| Non-Transferable License | 22 | 0.591 | 0.818 | 0.773 |
| Rofr/Rofo/Rofn | 17 | 0.412 | 0.824 | 1.000 |
| Volume Restriction | 17 | 0.000 | 0.765 | 0.765 |
| Competitive Restriction Exception | 16 | 0.062 | 0.750 | 0.750 |
| Notice Period To Terminate Renewal | 16 | 0.500 | 0.938 | 0.938 |
| Liquidated Damages | 14 | 0.429 | 0.357 | 0.643 |
| Irrevocable Or Perpetual License | 13 | 1.000 | 0.923 | 0.923 |
| Uncapped Liability | 13 | 0.154 | 0.923 | 0.923 |
| Affiliate License-Licensee | 12 | 0.083 | 0.833 | 0.833 |
| No-Solicit Of Employees | 10 | 0.700 | 1.000 | 1.000 |
| Warranty Duration | 10 | 0.300 | 0.600 | 0.700 |
| Joint Ip Ownership | 7 | 0.286 | 1.000 | 1.000 |
| No-Solicit Of Customers | 7 | 0.429 | 0.857 | 0.857 |
| Non-Disparagement | 7 | 0.429 | 1.000 | 0.857 |
| Affiliate License-Licensor | 6 | 0.000 | 1.000 | 1.000 |
| Third Party Beneficiary | 6 | 0.333 | 1.000 | 1.000 |
| Most Favored Nation | 3 | 0.333 | 0.667 | 0.667 |
| Unlimited/All-You-Can-Eat-License | 3 | 0.667 | 1.000 | 1.000 |
| Source Code Escrow | 1 | 1.000 | 0.000 | 1.000 |
| Price Restrictions | 0 | nan | nan | nan |
