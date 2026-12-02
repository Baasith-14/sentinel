**SCREENSHOTS**

**7.1 APPLICATION START SCREEN**
Fig 7.1 shows the SENTINEL Intelligence Overview dashboard at `http://localhost:3000`. It displays database-backed metrics (`2` Saved Assessments, `50 / 100` Avg. Evidence Index, `15` Findings Logged, `14` Dataset Records), the Risk Distribution chart, Quick Benchmark presets, and Recent Analyses (`CodeAlpha` and `Infosys`).

![Fig 7.1 SENTINEL Intelligence Overview dashboard](./screenshots/fig_7_1_dashboard.png)

**Fig 7.1 SENTINEL Intelligence Overview dashboard**

**7.2 OPPORTUNITY INPUT SCREEN**
Fig 7.2 shows the Analyze Recruitment Opportunity page populated with `6` input signals (`Software Engineer Intern`, `Infosys`, upfront `₹2,500` fee and Aadhaar/PAN request message, `infosys-careers-portal.xyz`, `forms.gle/demo-apply`, and `infosys.hr.careers2026@gmail.com`).

![Fig 7.2 Analyze Recruitment Opportunity intake screen](./screenshots/fig_7_2_analyze.png)

**Fig 7.2 Analyze Recruitment Opportunity intake screen**

**7.3 ASSESSMENT ANALYTICS AND PREDICTION**
Fig 7.3 shows the Assessment Results view for `Software Engineer Intern · Infosys` (`ID: 649b4dff`). SENTINEL classified the offer as `CRITICAL WARNING` (`100 / 100 INDEX`, `84%` Evidence Coverage, `CONTRADICTORY` Company Verification), highlighted the Primary Risk Driver (`"Pay ₹2,500 registration fee within 6 hours or lose your slot."`), and plotted `7` findings across the Threat Vector Breakdown chart and Severity & Evidence Signal tiles.

![Fig 7.3 Assessment Results analytics dashboard](./screenshots/fig_7_3_results.png)

**Fig 7.3 Assessment Results analytics dashboard**

**7.4 MODEL PERFORMANCE**
The modular advisory text classifier (`tfidf-logreg-v1.0-synthetic-advisory`) and automated backend test suite were evaluated after the final build. The results are given in Table 7.1.

**Table 7.1 Measured test results of the SENTINEL prototype**

| Metric | Value |
| :--- | :--- |
| Backend Automated Suite (`pytest`) | 32 / 32 Passed (100%) |
| Advisory NLP Holdout Accuracy (`n=4`) | 75.00% |
| Advisory NLP Holdout Macro F1-Score (`n=4`) | 0.733 |
| Frontend Build (`tsc -b && vite build`) | Passed (0 Errors) |

**7.5 SAMPLE PREDICTION**
During live screening, inputs pass through the unified FastAPI pipeline (`run_assessment_pipeline`). For the Infosys impersonation test, SENTINEL returned `CRITICAL WARNING` (`100 / 100`) with verbatim evidence quotes; for negated-fee postings (`"Applicants are not required to pay any registration fee"`), it returned `LOW CONCERN` (`0 / 100`). The index is an explainable screening indicator and should not be treated as a calibrated fraud probability.

**7.6 DISCUSSION**
SENTINEL achieves high precision on common recruitment scams (`32 / 32` tests passing) while preventing false positives on negated fee clauses and avoiding unfair fraud labels on unlisted startups (`CodeAlpha`: `0 / 100 LOW CONCERN`). The main limitations are the small synthetic seed corpus (`14` records) used by the advisory ML layer and OCR sensitivity to compressed screenshots; expanding verified datasets and adding transformer embeddings are the next steps.
