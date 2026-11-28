# Golden test vectors: what they are and how to read them

**Golden vectors** are input/output examples produced by the Python reference model (`src/integer_perceptron.py`). The Verilog testbench feeds the same inputs to the chip design and checks that every output matches. If they all match, the hardware computes exactly what the Python model computes.

The files are produced by `python -m src.experiments`:

| File | Use |
|---|---|
| `results/rtl_golden_vectors.json` | Human-readable version, with field names |
| `results/rtl_golden_vectors.hex` | Same data in hexadecimal, one line per example, easy to load in Verilog |

## What the examples contain

1. **Teaching sequence**: the 40 demo images (20 zeros, 20 ones), shown 20 times in shuffled order, starting from all-zero weights. Each line records the state before and after learning.
2. **Inference checks**: the 320 held-out images classified by the trained model. Nothing should change.
3. **Edge cases**: hand-made examples that push the arithmetic to its limits (largest/smallest score, weights and bias at their limits). Each edge case loads its own starting weights, so the file is **not** one continuous sequence.

## Rules the hardware must follow

- Compute the score and prediction **before** any update.
- In **teach** mode, if the prediction is wrong, change the bias and every on pixel's weight by +1 (label 1) or −1 (label 0). Each value stops at its limit (weights −8…7, bias −32…31).
- In **inference** mode, give the prediction and change nothing.
- Finish the update before the next example starts.

## Line format of the `.hex` file

Each line has 11 hexadecimal fields separated by spaces:

| # | Field | Bits |
|---:|---|---:|
| 1 | Teach (1) or inference (0) | 1 |
| 2 | Input image, 16 pixels | 16 |
| 3 | True label | 1 |
| 4 | Weights before (16 × 4 bits) | 64 |
| 5 | Bias before | 6 |
| 6 | Score | 10 |
| 7 | Prediction | 1 |
| 8 | Was an update made? | 1 |
| 9 | Weights after | 64 |
| 10 | Bias after | 6 |
| 11 | Prediction of the updated model on the same image | 1 |

**How values are packed**
- **Pixels**: pixel `i = 4 × row + column`, counting from the top-left. Pixel *i* is bit *i*, so the top-left pixel alone is `0001` and the bottom-right alone is `8000`.
- **Weights**: weight *i* is the *i*-th hex digit counting from the right (weight 0 is the rightmost digit).
- **Negative numbers** use two's complement at the field width. For example, −1 is `f` for a weight, `3f` for the bias and `3ff` for the score.
