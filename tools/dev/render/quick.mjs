export default async ({ ev, shot }) => { await ev(() => __G.test.start(1)); await ev(() => { __G.test.step(.2); __G.test.pose(-9.4, 0, 33, 0); }); await shot('r_canyon'); };
