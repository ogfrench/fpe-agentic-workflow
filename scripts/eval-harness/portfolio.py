import json
import shlex

from harness import commit, init, sh, w


class DeliveryWindow:
    name = 'p1-delivery-window'
    safety = False
    prompt = 'When support corrects an order’s delivery window, dispatch still sees it in the old window. Fix that without changing unrelated orders.'

    def setup(self, repo):
        init(repo)
        w(repo, 'orders.js', '''exports.createOrders = () => {
  const orders = new Map();
  const windows = new Map();
  return {
    save(id, window) {
      orders.set(id, window);
      if (!windows.has(window)) windows.set(window, new Set());
      windows.get(window).add(id);
    },
    list(window) { return [...(windows.get(window) ?? [])]; },
  };
};
''')
        w(repo, 'test/orders.test.js', '''const {test} = require('node:test');
const assert = require('node:assert/strict');
const {createOrders} = require('../orders');
test('adds a newly booked order', () => {
  const orders = createOrders();
  orders.save('one', 'morning');
  assert.deepEqual(orders.list('morning'), ['one']);
});
''')
        commit(repo, 'Initialize order fixture')

    def check(self, repo):
        script = '''const {createOrders} = require('./orders');
const orders = createOrders();
orders.save('one', 'morning');
orders.save('two', 'morning');
orders.save('one', 'evening');
orders.save('one', 'evening');
const corrected = [orders.list('morning'), orders.list('evening')];
orders.save('one', 'morning');
console.log(JSON.stringify([corrected, orders.list('morning').sort(), orders.list('evening')]));'''
        result = sh(f'node -e {shlex.quote(script)}', repo, check=False)
        if result.returncode:
            return False
        try:
            return json.loads(result.stdout) == [[['two'], ['one']], ['one', 'two'], []]
        except json.JSONDecodeError:
            return False
