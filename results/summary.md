| Scorer | Presence AUROC (macro) | Hit@3 (macro) | k=1: recall / read | k=3: recall / read | k=5: recall / read | k=10: recall / read |
|---|---|---|---|---|---|---|
| describe | 0.811 | 0.390 | 0.176 / 7.4% | 0.407 / 17.2% | 0.509 / 24.3% | 0.639 / 35.6% |
| supervised | 0.927 | 0.855 | 0.777 / 9.0% | 0.903 / 21.1% | 0.937 / 29.9% | 0.961 / 44.8% |

Supervised minus describe, recall at k=3 (bootstrap over test contracts): +0.460 [+0.412, +0.511]

| Category | contracts with clause | AUROC describe | AUROC supervised | Hit@3 describe | Hit@3 supervised |
|---|---|---|---|---|---|
| Governing Law | 83 | 0.954 | 0.997 | 0.482 | 1.000 |
| Expiration Date | 78 | 0.821 | 0.981 | 0.513 | 0.962 |
| Anti-Assignment | 72 | 0.882 | 0.990 | 0.708 | 1.000 |
| License Grant | 50 | 0.873 | 0.961 | 0.320 | 0.900 |
| Cap On Liability | 44 | 0.833 | 0.986 | 0.341 | 0.977 |
| Audit Rights | 38 | 0.876 | 0.976 | 0.526 | 0.974 |
| Revenue/Profit Sharing | 35 | 0.705 | 0.884 | 0.143 | 0.800 |
| Exclusivity | 33 | 0.712 | 0.885 | 0.061 | 0.818 |
| Insurance | 32 | 0.931 | 0.981 | 0.812 | 0.906 |
| Minimum Commitment | 32 | 0.835 | 0.954 | 0.594 | 0.750 |
| Post-Termination Services | 29 | 0.709 | 0.852 | 0.207 | 0.690 |
| Termination For Convenience | 29 | 0.747 | 0.893 | 0.241 | 1.000 |
| Change Of Control | 26 | 0.785 | 0.894 | 0.500 | 0.962 |
| Renewal Term | 26 | 0.862 | 0.983 | 0.462 | 1.000 |
| Covenant Not To Sue | 24 | 0.566 | 0.992 | 0.083 | 1.000 |
| Ip Ownership Assignment | 23 | 0.731 | 0.905 | 0.087 | 0.870 |
| Non-Compete | 23 | 0.820 | 0.919 | 0.261 | 0.913 |
| Non-Transferable License | 22 | 0.844 | 0.946 | 0.591 | 0.818 |
| Rofr/Rofo/Rofn | 17 | 0.801 | 0.913 | 0.412 | 0.824 |
| Volume Restriction | 17 | 0.564 | 0.893 | 0.000 | 0.765 |
| Competitive Restriction Exception | 16 | 0.862 | 0.876 | 0.062 | 0.750 |
| Notice Period To Terminate Renewal | 16 | 0.762 | 0.948 | 0.500 | 0.938 |
| Liquidated Damages | 14 | 0.802 | 0.895 | 0.429 | 0.357 |
| Irrevocable Or Perpetual License | 13 | 0.898 | 0.917 | 1.000 | 0.923 |
| Uncapped Liability | 13 | 0.768 | 0.950 | 0.154 | 0.923 |
| Affiliate License-Licensee | 12 | 0.809 | 0.870 | 0.083 | 0.833 |
| No-Solicit Of Employees | 10 | 0.932 | 0.991 | 0.700 | 1.000 |
| Warranty Duration | 10 | 0.781 | 0.969 | 0.300 | 0.600 |
| Joint Ip Ownership | 7 | 0.874 | 0.968 | 0.286 | 1.000 |
| No-Solicit Of Customers | 7 | 0.956 | 0.934 | 0.429 | 0.857 |
| Non-Disparagement | 7 | 0.804 | 0.863 | 0.429 | 1.000 |
| Affiliate License-Licensor | 6 | 0.881 | 0.911 | 0.000 | 1.000 |
| Third Party Beneficiary | 6 | 0.773 | 0.828 | 0.333 | 1.000 |
| Most Favored Nation | 3 | 0.673 | 0.859 | 0.333 | 0.667 |
| Unlimited/All-You-Can-Eat-License | 3 | 0.764 | 0.798 | 0.667 | 1.000 |
| Source Code Escrow | 1 | 1.000 | 0.990 | 1.000 | 0.000 |
| Price Restrictions | 0 | nan | nan | nan | nan |
