# Business Insights

## Key Metrics (Full Dataset, 45,000 Applications)
| KPI | Value |
|---|---|
| Total Applications | 45,000 |
| Approval Rate | 22.2% |
| Rejected | 39.1% |
| Pending (Document Verification + Underwriting Review) | 49.8% |
| Average Processing Days | 16.5 days |
| Average Loan Amount | $9,583 |

## Approval by Credit Risk Category
| Category | Approval Rate |
|---|---|
| Excellent | 20.5% |
| Good | 21.6% |
| Fair | 22.5% |
| Poor | 22.3% |

**Insight:** Approval rate is essentially flat across credit risk bands (20–23%), not the expected "better credit → higher approval" pattern. This suggests approval decisions in this dataset are not strongly driven by credit risk alone — worth a data-governance/model review to confirm underwriting rules are being captured correctly, or that other factors (e.g., debt ratios not in this dataset) dominate.

## Approval by Income Category
| Category | Approval Rate |
|---|---|
| Low | 40.4% |
| Medium | 22.1% |
| High | 17.2% |
| Very High | 9.3% |
**Insight:** Approval rate decreases as income category rises. Combined with `Loan_to_Income_Ratio`, this likely reflects high earners requesting proportionally larger loans (higher LTI), increasing rejection risk — recommend deeper LTI-segmented analysis before drawing policy conclusions.

## Approval by Loan Type
| Loan Type | Approval Rate |
|---|---|
| Debt Consolidation | 30.3% |
| Medical | 27.8% |
| Home Improvement | 26.3% |
| Personal | 20.1% |
| Education | 17.0% |
| Venture | 14.4% |

**Insight:** Debt Consolidation and Medical loans approve at roughly double the rate of Venture loans — useful for product-mix and risk-appetite discussions.

## Processing Time by Channel
| Channel | Avg Processing Days |
|---|---|
| Branch | 16.50 |
| Mobile App | 16.56 |
| Website | 16.56 |

**Insight:** Processing time is effectively uniform across channels (~16.5 days) — channel choice is not currently a meaningful efficiency lever; the dataset does not show a "digital is faster" effect, contrary to typical industry expectation. Recommend validating against the next data refresh.

## Recommendations
1. Investigate why credit risk category shows minimal influence on approval — confirm whether underwriting logic upstream is consistently applied.
2. Prioritize review of high-income/high-LTI applications, where rejection is concentrated despite strong income.
3. Reassess product strategy for Venture and Education loans given lower approval rates.
4. Since processing time is uniform across channels, focus efficiency initiatives on stage-level bottlenecks (Document Verification / Underwriting Review, which together hold ~50% of applications) rather than channel migration.
5. Use the Fraud Monitoring dashboard to ensure the flat approval-rate pattern by credit risk is not masking inconsistent or fraud-affected decisioning.
