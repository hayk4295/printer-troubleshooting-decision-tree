# Printer Troubleshooting Decision Tree

A standalone, dependency-free Python decision aid for local printer support. It uses manually supplied observations and suggests the next check. It does not scan a network, access a printer, submit a document, or change queues or devices.

Requires Python 3.10+. Run:

    python troubleshoot.py --interactive
    python troubleshoot.py --input paused-queue.json --json

In a batch input, you can omit any observation you don't know. Omitted values and the interactive answer `unknown` are handled without assuming a failure. The JSON file accepts these fields:

| Observation | Allowed values |
| --- | --- |
| power | yes, no, unknown |
| panel | ready, jam, paper, supplies, other, unknown |
| connection | usb, network, unknown |
| reachable | yes, no, unknown |
| queue | paused, stuck, empty, normal, unknown |
| test_page | pass, fail, not_tried, unknown |

The tool checks power, the device panel, connection visibility, test-page evidence, and queue observations. Its output is advice, not a diagnosis. Follow the product manual and get permission before changing shared devices or submitting a test page. Exit 0 means advice was generated; exit 2 means invalid input.

## Exercise

Run the example. It should recommend checking a paused queue. Copy the file and change `test_page` to `pass` and `queue` to `normal`; confirm the advice moves to application settings.

## Tests

    python -m unittest discover -v
