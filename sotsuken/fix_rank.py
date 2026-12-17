"""engine_fixed.html -> engine_fixed2.html: let the place search order the upper levels of the location tree.

minLocRankInSubtree returned at the first node of type "location". Every tree node with a numeric id is typed
"location", so for a 地方 or 都道府県 node without its own session the rank was undefined, the siblings tied, and
they kept the id order. Now a node without its own rank takes the smallest rank below it.
"""
s = open("engine_fixed.html").read()
old = """        if (node.type === "location" && node.id !== undefined && node.id !== null) {
          return (locRank && locRank[node.id] !== undefined) ? locRank[node.id] : fallback;
        }"""
new = """        if (node.type === "location" && locRank && locRank[node.id] !== undefined) return locRank[node.id];"""
assert s.count(old) == 1
open("engine_fixed2.html", "w").write(s.replace(old, new))
print("wrote engine_fixed2.html")
