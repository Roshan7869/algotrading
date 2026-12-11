import sys, time
sys.argv = ['x']
sys.path.insert(0, '/home/roshan/Downloads/Algotrading/research/swarm/work/QA3')
import why_zero as W
f, c = sys.argv[1] if len(sys.argv) > 2 else ('VectorStrategy_P3E_HYPEROPT.py', 'VectorStrategy_P3E_HYPEROPT'), None
t = time.time()
W.run('VectorStrategy_P3E_HYPEROPT.py', 'VectorStrategy_P3E_HYPEROPT')
print('elapsed %.1fs' % (time.time() - t))
