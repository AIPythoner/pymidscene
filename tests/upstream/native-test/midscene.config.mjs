import { defineTestProject, defineFileSetup } from '@midscene/test/config';
import { nodes, createContext } from './nodes.cjs';
export default defineTestProject({
  nodes,
  projects: [{
    name: 'interop', variables: { step: 2 }, files: { include: ['flow.yaml'] },
    fileSetup: defineFileSetup({ name: 'counter', setup: createContext }),
  }],
});
