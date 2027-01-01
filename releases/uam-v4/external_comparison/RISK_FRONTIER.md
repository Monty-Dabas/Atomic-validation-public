# Common-nucleus risk frontier (29 December 2026)

Transfer the distinction between a decision score and quadratic response cost, and the independent finite-error margin logic, from [Recognition Entropy Gates v5](https://github.com/Parveen117/Publications/blob/b881b5ceb8f60432a738e2e8864646cb80a89cb9/papers/entropy-gates/THEOREM.md) to the already-published matched UAM V4 / FRDM2012 comparison. The cost function below is a declared conventional decision model, not a new nuclear law or an inferred user's risk preference.

Let A=MAE and R=RMSE in keV per nucleon. For a declared nonnegative risk weight lambda in reciprocal (keV per nucleon), compare L=A+lambda R². On the exact decimal representations of the frozen summary, the loss difference UAM minus FRDM is DeltaA+lambda DeltaQ, where DeltaA=A_U-A_F<0 and DeltaQ=R_U²-R_F²>0. Consequently UAM minimizes this two-model cost iff lambda<-DeltaA/DeltaQ; FRDM minimizes it iff lambda is greater, and at equality the criterion ties. This follows directly from the affine expression; the squared term is derived from rounded RMSE summaries, not rebuilt raw MSE.

For a hypothetical independent metric error epsilon on all four nonnegative summary values, the sharp difference range at lambda>=0 is

    [DeltaA-2epsilon + lambda ((R_U-epsilon)^2-(R_F+epsilon)^2),
     DeltaA+2epsilon + lambda ((R_U+epsilon)^2-(R_F-epsilon)^2)].

Monotonicity of the square on nonnegative inputs and endpoint selection attain both extrema in the stipulated box. If the entire interval is negative choose UAM; if positive choose FRDM; otherwise withhold selection. This robust decision gate does not compensate a separately declared tail limit with a low average. Illustrative limits on frozen p99 and maximum (80 and 200 keV/A) admit FRDM but not UAM; these are explanatory controls chosen after seeing the summary, not preregistered deployment criteria.

## Results on the unchanged 3,448-nucleus intersection

* UAM: MAE 6.1442, RMSE 21.4926 keV/A; FRDM: MAE 6.6248, RMSE 13.4898 keV/A. UAM also wins median and p95, FRDM wins p99 and maximum. Neither dominates across these metrics.
* Nominal crossover lambda is approximately 0.0017167333 (keV/A)^-1.
* With illustrative epsilon=0.01 keV/A on each stored MAE/RMSE, robust UAM selection holds only below 0.0016411922, robust FRDM above 0.0017926529. Inside or on that ambiguity band withhold a unique model choice. Use the exact rational numbers in the certificate, not rounded presentation values.

This is a retrospective cost-sensitivity calculation on historical matched summaries. The error width and cost weight are not fitted, physical, statistical confidence or safety bounds. Neither a risk preference nor a deployment threshold follows from the ontology. Before operational use declare the cost and tail limits prospectively, validate on a truly independent nucleus cohort, retain abstentions and compare at matched coverage. No source data, model weights, or previous benchmark were changed.

```sh
python -B releases/uam-v4/external_comparison/risk_frontier.py --self-test
python -B releases/uam-v4/external_comparison/risk_frontier.py
```

[Exact frontier](RISK_FRONTIER.json) · [Frozen source summary](uam_v4_vs_frdm2012_summary.json).

## 1 January — shared recognition-engine interface

Use a trusted [canonical RKF checkout at 836b3e3](https://github.com/Monty-Dabas/Recognition-Kernel-Framework/tree/836b3e3b48605492ac3c52ea80b1e18ba8af4a9b)
and explicitly declare the cost weight, illustrative bound width and both
independent tail caps:

```sh
python3.12 -B releases/uam-v4/external_comparison/risk_frontier.py \
  --rkf-checkout /path/to/rkf --weight 0.002 --epsilon 0.01 \
  --p99-cap 80 --maximum-cap 200
```

The existing matched-summary loader and frontier admission rule remain in
place. The canonical typed representation reads the sharp cost difference
from the four box coordinates: the two MAEs and two risk-weighted squared
RMSE terms (explicitly converted to the common keV/A unit). It compares
exactly against the existing frontier's decision, including equality HOLD;
a disagreement refuses. Tail eligibility is still evaluated by the existing
separate gate on the frozen summary. The combined report withholds if the
cost-selected model violates either declared cap; it does not silently
substitute the other model. At weight zero the cost favors UAM but these
illustrative tail caps withhold it; at 0.002 FRDM wins and passes both caps.

This is a historical matched-summary decision interface, not new nuclear
predictions, statistical confidence intervals, live measurements or physical
validation; the four-coordinate error box and tail caps are caller choices.
The no-argument report and its frozen JSON remain byte-identical.
