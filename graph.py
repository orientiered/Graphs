import sys
from dataclasses import dataclass, field
import graphviz
from queue import Queue

START_ID = -1
END_ID = -2

def id2name(id):
    if id == START_ID:
        return "Start"
    if id == END_ID:
        return "End"

    return f"\"{str(id)}\""

def node_label(id, node):
    if id == START_ID:
        name = "Start"
    elif id == END_ID:
        name = "End"
    else:
        name = f"({id})"

    if node.seq == 0:
        return name

    return f"{name} {node.seq}"

@dataclass
class Node:
    in_nodes: set[int] = field(default_factory=set)
    out_nodes: set[int] = field(default_factory=set)
    seq: int = field(default_factory=int)

    def write_dot(self, dot: graphviz.Digraph, id):
        dot.node(id2name(id), label=node_label(id, self))
        for node in self.out_nodes:
            dot.edge(id2name(id), id2name(node))
    
@dataclass
class Graph:
    nodes: dict[int, Node] = field(default_factory=dict)

    def get_node(self, idx):
        if idx not in self.nodes.keys():
            self.nodes[idx] = Node()

        return self.nodes[idx]

    def add_edge(self, u, v):
        self.get_node(u).out_nodes.add(v)
        self.get_node(v).in_nodes.add(u)

    def insert_start_end(self):
        self.nodes[START_ID] = Node()
        self.nodes[END_ID] = Node()

        for id, node in self.nodes.items():
            if id == START_ID or id == END_ID:
                continue

            if len(node.in_nodes) == 0:
                node.in_nodes.add(START_ID)
                self.get_node(START_ID).out_nodes.add(id)

            if len(node.out_nodes) == 0:
                node.out_nodes.add(END_ID)
                self.get_node(END_ID).in_nodes.add(id)

    def topo_sort(self) -> bool:
        # Depth first search, assign seq in the reverse order at exit
        colors = { key : 0 for key in self.nodes}
        # 0 - white
        # 1 - gray
        # 2 - black
        current_seq = len(self.nodes)
        has_loops = False

        def traverse(v):
            nonlocal current_seq, has_loops

            colors[v] = 1

            v_node = self.get_node(v)
            for u in v_node.out_nodes:
                if colors[u] == 0:
                    traverse(u)
                elif colors[u] == 1:
                    has_loops = True

            colors[v] = 2
            v_node.seq = current_seq
            current_seq -= 1

        traverse(START_ID)
        for v in self.nodes:
            if colors[v] == 0:
                traverse(v)

        if has_loops:
            print("Loop detected")

        return has_loops

    def dominator_tree(self, postdom = False) -> Graph:
        order = list(self.nodes.keys())
        # nodes in topological order
        # for postdominator reversing sequence
        def topo_idx(v):
            seq = self.get_node(v).seq
            return seq if not postdom else len(self.nodes) - seq
        
        order.sort(key=topo_idx)

        dom : dict[int, set] = {}
        s = END_ID if postdom else START_ID 
        # all dominators for node v is intersection of dominators of predecessors 
        for v in order:
            if v == s:
                dom[v] = {s}
                continue

            v_node = self.get_node(v)
            preds = v_node.out_nodes if postdom else v_node.in_nodes

            dom[v] = {v} | set.intersection( *(dom[p] for p in preds) )

        idom = Graph()
        for v in order[1:]:
            dom[v].remove(v)
            strict_dom = max(dom[v], key=topo_idx) 
            idom.add_edge(strict_dom, v)

        return idom

    def postdom_tree(self) -> Graph:
        return self.dominator_tree(True)
            
    def gen_dot(self) -> graphviz.Digraph:
        dot = graphviz.Digraph("Graph")
        dot.attr(rankdir='LR')
        dot.attr(node='shape=ellipse, style=filled, fillcolor=blue')

        for id, node in self.nodes.items():
            node.write_dot(dot, id)

        return dot

def parse_graph(filename: str) -> Graph:
    graph = Graph()

    with open(filename) as f:
        for line in f:
            node_idxs = list(map(int, line.split()))
            if not node_idxs:
                continue

            current = node_idxs[0]
            graph.get_node(current)

            for v in node_idxs[1:]:
                graph.add_edge(current, v)
        
    return graph


def generate_svg(dot: graphviz.Digraph, name):
    dot.render(name, format='svg', cleanup=True)

def main():

    filename = sys.argv[1]
    graph = parse_graph(filename)

    dot_original = graph.gen_dot()

    graph.insert_start_end()
    dot_start_end = graph.gen_dot()

    if graph.topo_sort():
        sys.exit(1)

    generate_svg(dot_original, filename+"_0")
    generate_svg(dot_start_end, filename+"_start")
    generate_svg(graph.gen_dot(), filename+"_topo")

    idom = graph.dominator_tree()
    generate_svg(idom.gen_dot(), filename+"_idom")

    pdom = graph.postdom_tree()
    generate_svg(pdom.gen_dot(), filename+"_pdom")

if __name__ == '__main__':
    main()