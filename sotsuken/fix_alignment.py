"""The fix to the thesis engine (index_region_alpha_demo.html), as one text replacement.

Problem: the compaction QP (StoryFlow 5.4) is primal infeasible in every condition of the alpha demo (OSQP status 3):
the alignment equalities (5b) contradict the din equalities (5c), dout (5d) or the order (5a). The engine then falls
back to its own ADMM, which returns a point that breaks the equalities, so lines step up and down inside a session.

Fix: start from (5a)(5c)(5d) only, then add the alignment of one matched session pair at a time and keep it only if
OSQP still solves; a pair that fails is retried line by line. Every kept equality holds exactly.

    python3 fix_alignment.py index_region_alpha_demo.html engine_fixed.html
"""
import sys

src = open(sys.argv[1]).read()
A = "        var cons = buildConstraintsRows(ds, varIx, din, dout, epsOrder);\n"
assert src.count(A) == 1
src = src.replace(A, A + """
        // ---- fix: keep only the alignment equalities (5b) that leave the QP feasible ----
        // ponytail: greedy in time order, one OSQP solve per try (about 30-80 per layout); maximal, not maximum.
        if (options.algorithm.useOSQP && osqpModule) {
          var alignOf = function (t) { return ds.d3.time[t].d3 && ds.d3.time[t].d3.alignment; };
          var all = [];
          for (var ta = 0; ta < nTimes - 1; ta++) { var al0 = alignOf(ta); all.push(al0 ? al0.alignedSegments || [] : []); if (al0) al0.alignedSegments = []; }
          var feasible = function () { return !!solveQP_OSQP(Q, q, buildConstraintsRows(ds, varIx, din, dout, epsOrder), rho, sigma, maxIter, epsAbs, epsRel); };
          var warn0 = console.warn; console.warn = function () { }; // infeasible tries are expected here
          var dropped = 0;
          for (var tb = 0; tb < nTimes - 1; tb++) {
            var alb = alignOf(tb); if (!alb) continue;
            var groups = {};
            all[tb].forEach(function (sg) { var k = sg.sidL + "|" + sg.sidR; (groups[k] = groups[k] || []).push(sg); });
            Object.keys(groups).forEach(function (k) {
              var kept = alb.alignedSegments;
              alb.alignedSegments = kept.concat(groups[k]);
              if (feasible()) return;
              alb.alignedSegments = kept;
              groups[k].forEach(function (sg) {
                var before = alb.alignedSegments;
                alb.alignedSegments = before.concat([sg]);
                if (!feasible()) { alb.alignedSegments = before; dropped++; }
              });
            });
          }
          console.warn = warn0;
          ds.d3.alignmentDropped = dropped;
          cons = buildConstraintsRows(ds, varIx, din, dout, epsOrder);
        }
""")
open(sys.argv[2], "w").write(src)
