# The incumbent's way of answering with nothing learned, on the five train kinds

Measured by the coordinator on the real instances (8 seeds, the registered budget), with two **controls**: the
incumbent's own class with an `acquire` that learns nothing (it returns the capability the incumbent would
return if its search had ended at the weights it started from; no second policy; nothing spent) and the
incumbent's `apply` unchanged. One control makes no further constructions on a new problem, the other makes the
incumbent's six wherever its fast constructor applies (the incumbent itself decides this from a trial on the
training instances). In the prediction form a control has no capability and answers as untrained.

The **learned part** is the acquired score minus the best of the untrained answer and the two controls.

| category | untrained | control, no further constructions | control, six further constructions | acquired | best with nothing learned | learned part |
|---|---|---|---|---|---|---|
| binpacking | 0.9260 | 0.9389 | 0.9389 | 0.9874 | 0.9389 | +0.0485 |
| jobshop | 0.8046 | 0.8056 | 0.8042 | 0.9056 | 0.8056 | +0.1000 |
| quadassign | 0.3765 | 0.4578 | 0.4578 | 0.5516 | 0.4578 | +0.0938 |
| knapsack | 0.8388 | 0.8455 | 0.8590 | 0.8805 | 0.8590 | +0.0214 |
| forecasting | 0.9255 | 0.9255 | 0.9255 | 0.9395 | 0.9255 | +0.0140 |

Every seed (untrained; control without and with further constructions; acquired):

## binpacking

| seed | untrained | control, none | control, six | acquired |
|---|---|---|---|---|
| 12101 | 0.9203 | 0.9412 | 0.9412 | 0.9875 |
| 12102 | 0.9299 | 0.9370 | 0.9370 | 0.9875 |
| 12103 | 0.9190 | 0.9387 | 0.9387 | 0.9875 |
| 12104 | 0.9304 | 0.9415 | 0.9415 | 0.9867 |
| 12105 | 0.9294 | 0.9354 | 0.9354 | 0.9875 |
| 12106 | 0.9251 | 0.9393 | 0.9393 | 0.9875 |
| 12107 | 0.9243 | 0.9383 | 0.9383 | 0.9875 |
| 12108 | 0.9295 | 0.9396 | 0.9396 | 0.9875 |

## jobshop

| seed | untrained | control, none | control, six | acquired |
|---|---|---|---|---|
| 12101 | 0.7984 | 0.8005 | 0.7979 | 0.9235 |
| 12102 | 0.8102 | 0.8080 | 0.8068 | 0.9178 |
| 12103 | 0.8043 | 0.8035 | 0.8044 | 0.8906 |
| 12104 | 0.8056 | 0.8133 | 0.8112 | 0.8902 |
| 12105 | 0.8015 | 0.8123 | 0.8044 | 0.9143 |
| 12106 | 0.8054 | 0.7934 | 0.8017 | 0.8771 |
| 12107 | 0.8035 | 0.8099 | 0.8053 | 0.9188 |
| 12108 | 0.8081 | 0.8037 | 0.8023 | 0.9123 |

## quadassign

| seed | untrained | control, none | control, six | acquired |
|---|---|---|---|---|
| 12101 | 0.3919 | 0.4456 | 0.4456 | 0.6122 |
| 12102 | 0.3912 | 0.4613 | 0.4613 | 0.4957 |
| 12103 | 0.3670 | 0.4667 | 0.4667 | 0.6023 |
| 12104 | 0.3696 | 0.4792 | 0.4792 | 0.4595 |
| 12105 | 0.3594 | 0.4354 | 0.4354 | 0.5285 |
| 12106 | 0.3686 | 0.4580 | 0.4580 | 0.6019 |
| 12107 | 0.3849 | 0.4736 | 0.4736 | 0.5476 |
| 12108 | 0.3793 | 0.4425 | 0.4425 | 0.5651 |

## knapsack

| seed | untrained | control, none | control, six | acquired |
|---|---|---|---|---|
| 12101 | 0.8396 | 0.8438 | 0.8559 | 0.9160 |
| 12102 | 0.8361 | 0.8572 | 0.8630 | 0.8361 |
| 12103 | 0.8391 | 0.8491 | 0.8635 | 0.9169 |
| 12104 | 0.8360 | 0.8410 | 0.8593 | 0.8800 |
| 12105 | 0.8376 | 0.8472 | 0.8650 | 0.9095 |
| 12106 | 0.8356 | 0.8395 | 0.8605 | 0.8985 |
| 12107 | 0.8445 | 0.8385 | 0.8512 | 0.8445 |
| 12108 | 0.8423 | 0.8481 | 0.8540 | 0.8423 |

## forecasting

| seed | untrained | control, none | control, six | acquired |
|---|---|---|---|---|
| 12101 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
| 12102 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
| 12103 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
| 12104 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
| 12105 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
| 12106 | 0.9255 | 0.9255 | 0.9255 | 0.9255 |
| 12107 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
| 12108 | 0.9255 | 0.9255 | 0.9255 | 0.9415 |
