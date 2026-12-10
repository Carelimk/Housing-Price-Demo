# Model Card — Housing Price Regression

## Identity

| Field | Value |
|---|---|
| Model | Ordinary least squares `LinearRegression` |
| Version | `1.0.0` |
| Target | `price` |
| Features | square footage, bedrooms, bathrooms, year built, lot size, distance to city centre, school rating |
| Training data | 50 synthetic labelled rows; 40 fit / 10 hold-out |
| Artifact | `artifacts/model.joblib` + `model_metadata.json` |

## Intended use

Demonstration of an end-to-end prediction service, not a valuation or lending
decision system. Predictions are only meaningful inside the observed feature
ranges in `model_metadata.json`.

## Hold-out metrics

| Metric | Value |
|---|---:|
| MAE | 7,916.20 |
| RMSE | 10,277.05 |
| R² | 0.981124 |

The hold-out contains only 10 rows. This is enough for a smoke-level signal, not
enough to establish production accuracy.

## Important limitation: collinearity

All seven features are strongly correlated with each other in this synthetic
dataset. Pairwise correlations are roughly `0.91–0.99`; in particular:

```text
square_footage vs lot_size                    0.99
square_footage vs distance_to_city_center     0.98
distance_to_city_center vs school_rating      0.98
```

As a result, individual OLS coefficients are unstable and can have surprising
signs:

```text
square_footage            negative
bedrooms                  negative
distance_to_city_center   positive
```

The model still predicts the training distribution well, but the coefficients
must **not** be interpreted as causal effects. In a real project, the next step
would be to inspect the data-generating process and business meaning before
accepting these directions.

## Plausible improvements

1. **Verify the data semantics.** A positive price/distance relationship may
   indicate the distance field is encoded differently from its label, or that
   the synthetic data generator used a different relationship.
2. **Reduce collinearity.** Fit a smaller, domain-driven model (for example
   square footage + school rating) and report that it loses some R² but gains
   interpretability. A two-feature experiment in this repository produced
   R² ≈ 0.966 with positive coefficients for both features.
3. **Standardize and regularize.** Ridge/Lasso can stabilize coefficients, but
   regularization does not create information that is absent from a collinear
   dataset. The model must be retrained and evaluated through the retrain
   pipeline, and the change must be deliberate rather than hidden.
4. **Use predictive rather than causal language.** Report MAE/RMSE and
   permutation importance instead of presenting raw coefficients as business
   effects.
5. **Collect more independent data.** This is the only real fix for severe
   multicollinearity if the goal is to estimate separate feature effects.

The current `ml.retrain_pipeline` reports maximum pairwise correlation, maximum
VIF, and coefficient-sign warnings instead of silently changing the model.
