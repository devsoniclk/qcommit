# qcommit

How much quantum computing time should you prepay?

Providers sell QPU time pay-as-you-go or as prepaid commitments: a lower rate, a minimum purchase, and units that expire. IBM, for example, publishes pay-as-you-go, Flex (400 minute minimum, use within a year) and Premium (5,200 minute minimum) plans. Commit too little and you pay list price; commit too much and prepaid minutes expire.

qcommit simulates a year of demand from your monthly history (with growth) or a 90% interval, sizes each plan's commitment with the newsvendor rule (commit to the demand quantile at 1 minus rate over overage rate), and ranks plans by expected cost, P90 cost, expected waste and overage.

```
qcommit examples/config.json
qcommit config.json --json
```

**Rates in the example are illustrative** and the demand history is made up. Check current pricing and your contract.

## Install

```bash
pip install "git+https://github.com/devsoniclk/qcommit.git"
```

## Limits

Unused units are treated as worthless at expiry, and overage is billed at one rate. Monthly demand is bootstrapped independently; strongly seasonal or trending programmes should use the interval form or more history.

## Related work

Cloud FinOps tools size savings plans for ordinary compute. We found no tool for quantum computing commitments.

MIT licensed. No dependencies.
