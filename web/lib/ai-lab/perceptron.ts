// "Neuron explorer" (Rasikh B11 AI lab): one artificial neuron that pupils tune by hand and then
// watch learn from its errors (the perceptron rule). Points are on a grid the pupil fills in.
// Runs on the device; no AI service.

export type LabelledPoint = { x: number; y: number; label: 0 | 1 };
export type Neuron = { w1: number; w2: number; bias: number };

export function fire(n: Neuron, x: number, y: number): 0 | 1 {
  return n.w1 * x + n.w2 * y + n.bias >= 0 ? 1 : 0;
}

export function accuracy(n: Neuron, points: LabelledPoint[]): number {
  if (points.length === 0) return 0;
  return points.filter((p) => fire(n, p.x, p.y) === p.label).length / points.length;
}

/** One pass of learning from error: for each wrong point, nudge the weights towards the right
 * answer by `rate`. Returns the new neuron and how many points were wrong in this pass. */
export function learnStep(n: Neuron, points: LabelledPoint[], rate = 0.1): { neuron: Neuron; errors: number } {
  let { w1, w2, bias } = n;
  let errors = 0;
  for (const p of points) {
    const err = p.label - fire({ w1, w2, bias }, p.x, p.y);
    if (err !== 0) {
      errors += 1;
      w1 += rate * err * p.x;
      w2 += rate * err * p.y;
      bias += rate * err;
    }
  }
  return { neuron: { w1, w2, bias }, errors };
}

/** Learn until every point is right or `maxPasses` is reached (points that no straight line can
 * separate never reach zero errors, which is a lesson in itself). */
export function learn(n: Neuron, points: LabelledPoint[], rate = 0.1, maxPasses = 100): { neuron: Neuron; passes: number; separated: boolean } {
  let current = n;
  for (let pass = 1; pass <= maxPasses; pass++) {
    const { neuron, errors } = learnStep(current, points, rate);
    current = neuron;
    if (errors === 0) return { neuron: current, passes: pass, separated: true };
  }
  return { neuron: current, passes: maxPasses, separated: accuracy(current, points) === 1 };
}
