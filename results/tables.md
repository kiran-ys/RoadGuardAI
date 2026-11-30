## Model comparison
| model   |   precision |   recall |     f1 |   mAP50 |   mAP50_95 |   inference_ms |   fps |
|:--------|------------:|---------:|-------:|--------:|-----------:|---------------:|------:|
| yolo11n |       0.363 |   0.3589 | 0.3609 |   0.324 |      0.137 |             29 |  34.5 |

## Robustness (mAP50 under different conditions)
| condition   |   precision |   recall |   mAP50 |   drop_vs_original |
|:------------|------------:|---------:|--------:|-------------------:|
| original    |      0.3599 |   0.3557 |  0.322  |             0      |
| dark        |      0.363  |   0.3182 |  0.3056 |            -0.0164 |
| bright      |      0.343  |   0.3233 |  0.2991 |            -0.0229 |
| shadow      |      0.3348 |   0.3196 |  0.287  |            -0.035  |
| blur        |      0.2754 |   0.149  |  0.1322 |            -0.1898 |

## Local-domain study (Indian roads)
| test_set                |   precision |   recall |     f1 |   mAP50 |
|:------------------------|------------:|---------:|-------:|--------:|
| all public val          |      0.363  |   0.3589 | 0.3609 |  0.324  |
| India val (1546 images) |      0.425  |   0.3235 | 0.3674 |  0.3258 |
| Czech val (561 images)  |      0.2691 |   0.3102 | 0.2882 |  0.2101 |
