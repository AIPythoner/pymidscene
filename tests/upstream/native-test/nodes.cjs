const { defineNode, z } = require('@midscene/test');
exports.nodes = [
  defineNode({
    name: 'counter.add', stringInputKey: false,
    inputSchema: z.strictObject({ value: z.number() }),
    execute: async ({ input, context }) => ({ data: context.count += input.value }),
  }),
  defineNode({
    name: 'counter.check', stringInputKey: 'expected',
    inputSchema: z.strictObject({ expected: z.string() }),
    execute: async ({ input, context }) => {
      if (String(context.count) !== input.expected) throw Error('unexpected count: ' + context.count);
      return { data: context.count };
    },
  }),
];
exports.createContext = () => ({ count: 0 });
