# Vector's unit tests

Tests for `../config/`: a file per source under the side that parses it (`collector/`,
`aggregator/`), and `collector/pipeline.yaml` for pod lines and the common end. CI runs them
(`.forgejo/workflows/lint.yml`). By hand, from this directory, one file per run (`vector test`
keeps every test's memory until it exits):

```sh
export NODE_NAME=cp-1 NODE_DOMAIN=hirednoobs.com
vector test ../config/common/*.yaml ../config/collector/*.yaml collector/<file>.yaml
vector test ../config/common/*.yaml ../config/aggregator/*.yaml aggregator/<file>.yaml
```

The remaps read `NODE_NAME` and `NODE_DOMAIN`. The aggregator's data paths are relative to the
working directory: here, `geo/` holds MaxMind's test databases ([geo/README.md](geo/README.md))
and `threat/` a few made-up indicators.

Each test case is a run of its own, so related lines share one: an input each, and a condition
each that starts with an assertion only its own line meets (its `_msg`, `event.id`, ...). Vector
passes a condition if any one event meets it, and checks each condition on its own.
`no_outputs_from` fails if any of the test's events reaches the component.
