// 批量渲染公式：stdin 读 JSON（[{tex, display}]），stdout 写 JSON（[html|null]）。
// 由 build.py 调用；一次进程启动渲染全站公式，比逐个 spawn 快两个数量级。
const path = require('path');

let buf = '';
process.stdin.on('data', (d) => (buf += d));
process.stdin.on('end', () => {
  let katex;
  try {
    katex = require(path.join(process.cwd(), 'tmp', 'node', 'node_modules', 'katex'));
  } catch (e) {
    process.stderr.write('找不到 katex 模块：' + e.message + '\n');
    process.exit(2);
  }
  let items;
  try {
    items = JSON.parse(buf || '[]');
  } catch (e) {
    process.stderr.write('输入不是合法 JSON：' + e.message + '\n');
    process.exit(3);
  }
  const out = items.map((it) => {
    try {
      return katex.renderToString(it.tex, {
        displayMode: !!it.display,
        throwOnError: false,
        strict: 'ignore',
        output: 'htmlAndMathml',
      });
    } catch (e) {
      return null;
    }
  });
  process.stdout.write(JSON.stringify(out));
});
