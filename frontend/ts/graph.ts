import * as d3 from "d3";

export interface ViewNode extends d3.SimulationNodeDatum {
  id: string;
  name: string;
  difficulty: number;
  category: string;
  mastered: boolean;
  isTarget: boolean;
  isCritical: boolean;
}

export interface ViewLink {
  source: string;
  target: string;
  low?: boolean;
}

type SimLink = d3.SimulationLinkDatum<ViewNode>;

function linkNode(value: ViewNode | string | number): ViewNode {
  return value as unknown as ViewNode;
}

// 各状态的颜色：未掌握 / 已掌握 / 目标 / 关键缺失（创新点③的"颜色通道"）
export const NODE_COLORS = {
  unmastered: "#5B89B8",
  mastered: "#4E9E77",
  target: "#C9697A",
  critical: "#D8A35C",
};

// 依赖边（箭头）的颜色
export const EDGE_COLOR = "#C9D2DC";

let colorBlind = false;

// 把普通颜色转换成"绿色盲(Deuteranopia)"视角下的颜色，供色盲模拟使用
function deuteranopiaHex(hex: string): string {
  const n = parseInt(hex.slice(1), 16);
  const r = (n >> 16) & 255;
  const g = (n >> 8) & 255;
  const b = n & 255;
  const m = [0.367, 0.861, -0.228, 0.280, 0.673, 0.047, -0.012, 0.043, 0.969];
  const rr = m[0] * r + m[1] * g + m[2] * b;
  const gg = m[3] * r + m[4] * g + m[5] * b;
  const bb = m[6] * r + m[7] * g + m[8] * b;
  const cl = (v: number) => Math.max(0, Math.min(255, Math.round(v)));
  return `#${((cl(rr) << 16) | (cl(gg) << 8) | cl(bb)).toString(16).padStart(6, "0")}`;
}

// 根据节点状态选颜色；开启色盲模式时返回转换后的颜色
function nodeColor(node: ViewNode): string {
  let color: string;
  if (node.mastered) color = NODE_COLORS.mastered;
  else if (node.isTarget) color = NODE_COLORS.target;
  else if (node.isCritical) color = NODE_COLORS.critical;
  else color = NODE_COLORS.unmastered;
  return colorBlind ? deuteranopiaHex(color) : color;
}

export interface GraphCallbacks {
  onNodeClick: (id: string) => void;
  onNodeDblClick: (id: string) => void;
}

// 创建图谱渲染器：负责把数据画成 D3 力导向图（节点 + 箭头边 + 交互）
export function createGraphRenderer(
  svgElement: SVGSVGElement,
  tooltipElement: HTMLDivElement,
  callbacks: GraphCallbacks,
) {
  let width = svgElement.clientWidth || 900;
  let height = svgElement.clientHeight || 600;

  const svg = d3.select(svgElement);
  svg.selectAll("*").remove();

  svg
    .append("defs")
    .append("marker")
    .attr("id", "arrowhead")
    .attr("viewBox", "0 -5 10 10")
    .attr("refX", 16)
    .attr("refY", 0)
    .attr("markerWidth", 7)
    .attr("markerHeight", 7)
    .attr("orient", "auto")
    .append("path")
    .attr("d", "M0,-5L10,0L0,5")
    .attr("fill", EDGE_COLOR);

  const linkLayer = svg.append("g");
  const nodeLayer = svg.append("g");

  let simulation: d3.Simulation<ViewNode, undefined> | null = null;
  let clickTimer: ReturnType<typeof setTimeout> | null = null;
  let currentNodes: ViewNode[] = [];

  // 给边和箭头重新上色（色盲模式会换成另一组颜色）
  function applyEdgeColor() {
    const c = colorBlind ? deuteranopiaHex(EDGE_COLOR) : EDGE_COLOR;
    svg.select<SVGPathElement>("#arrowhead path").attr("fill", c);
    linkLayer.selectAll<SVGLineElement, SimLink>("line").attr("stroke", c);
  }

  // 切换色盲模拟模式
  function setColorBlindMode(on: boolean) {
    colorBlind = on;
    update(currentNodes);
    applyEdgeColor();
  }

  // 用新数据重画整张图：建节点、建边，并加力导向布局与拖拽/悬停交互
  function setData(nodes: ViewNode[], links: ViewLink[]) {
    currentNodes = nodes;
    const simLinks = links.map((l) => ({ source: l.source, target: l.target }));

    const link = linkLayer
      .selectAll<SVGLineElement, SimLink>("line")
      .data(simLinks, (l) => `${String(l.source)}->${String(l.target)}`)
      .join("line")
      .attr("class", "link")
      .attr("marker-end", "url(#arrowhead)")
      .attr("stroke-dasharray", (l) =>
        (l as { low?: boolean }).low ? "5,3" : null,
      );

    const node = nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .data(nodes, (n) => n.id);

    const nodeEnter = node
      .enter()
      .append("g")
      .attr("class", "node")
      .call(
        d3
          .drag<SVGGElement, ViewNode>()
          .on("start", (event, d) => {
            if (!event.active) simulation?.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on("drag", (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on("end", (event, d) => {
            if (!event.active) simulation?.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          }),
      );

    // 给每个节点叠四种图形，实现"颜色+形状"双通道：
    // 方块框=关键缺失、圆环=目标、对勾=已掌握、普通圆=未掌握
    nodeEnter
      .append("rect")
      .attr("class", "node-rect")
      .attr("x", -12)
      .attr("y", -12)
      .attr("width", 24)
      .attr("height", 24)
      .attr("rx", 7)
      .attr("display", "none");

    nodeEnter
      .append("circle")
      .attr("class", "node-core")
      .attr("r", 14)
      .attr("stroke", "#fff")
      .attr("stroke-width", 2)
      .attr("fill", "#4A90D9");

    nodeEnter
      .append("circle")
      .attr("class", "node-ring")
      .attr("r", 18)
      .attr("fill", "none")
      .attr("stroke-width", 3)
      .attr("display", "none");

    nodeEnter
      .append("path")
      .attr("class", "node-check")
      .attr("d", "M-5 -1 L-2 2 L5 -3")
      .attr("fill", "none")
      .attr("stroke", "#fff")
      .attr("stroke-width", 2.5)
      .attr("stroke-linecap", "round")
      .attr("stroke-linejoin", "round")
      .attr("display", "none");

    nodeEnter
      .append("text")
      .attr("dy", 30)
      .attr("text-anchor", "middle")
      .attr("class", "node-label")
      .text((d) => d.name);

    node.exit().remove();

    const nodeAll = nodeEnter.merge(node);
    nodeAll
      .on("click", (event, d) => {
        event.stopPropagation();
        if (clickTimer) return;
        clickTimer = setTimeout(() => {
          clickTimer = null;
          callbacks.onNodeClick(d.id);
        }, 250);
      })
      .on("dblclick", (event, d) => {
        event.stopPropagation();
        if (clickTimer) {
          clearTimeout(clickTimer);
          clickTimer = null;
        }
        callbacks.onNodeDblClick(d.id);
      })
      .on("mouseover", (event, d) => {
        tooltipElement.textContent = `${d.name} · 难度 ${d.difficulty}`;
        tooltipElement.classList.remove("hidden");
      })
      .on("mousemove", (event) => {
        tooltipElement.style.left = `${event.offsetX + 12}px`;
        tooltipElement.style.top = `${event.offsetY + 12}px`;
      })
      .on("mouseout", () => tooltipElement.classList.add("hidden"));

    simulation = d3
      .forceSimulation<ViewNode>(nodes)
      .force(
        "link",
        d3
          .forceLink<ViewNode, SimLink>(simLinks)
          .id((d) => d.id)
          .distance(120),
      )
      .force("charge", d3.forceManyBody().strength(-320))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .on("tick", () => {
        link
          .attr("x1", (d) => linkNode(d.source).x ?? 0)
          .attr("y1", (d) => linkNode(d.source).y ?? 0)
          .attr("x2", (d) => linkNode(d.target).x ?? 0)
          .attr("y2", (d) => linkNode(d.target).y ?? 0);
        nodeAll.attr("transform", (d) => `translate(${d.x ?? 0},${d.y ?? 0})`);
      });

    update(nodes);
    applyEdgeColor();
  }

  // 刷新节点外观：按状态上色，并按状态显示/隐藏方块框、圆环、对勾
  function update(nodes: ViewNode[]) {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .select<SVGCircleElement>("circle.node-core")
      .attr("fill", (d) => nodeColor(byId.get(d.id) ?? d));
    nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .select<SVGRectElement>("rect.node-rect")
      .attr("fill", (d) => nodeColor(byId.get(d.id) ?? d));
    nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .select<SVGRectElement>("rect.node-rect")
      .attr("display", (d) => ((byId.get(d.id) ?? d).isCritical ? null : "none"));
    nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .select<SVGCircleElement>("circle.node-core")
      .attr("display", (d) => ((byId.get(d.id) ?? d).isCritical ? "none" : null));
    nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .select<SVGCircleElement>("circle.node-ring")
      .attr("stroke", (d) => nodeColor(byId.get(d.id) ?? d))
      .attr("display", (d) => ((byId.get(d.id) ?? d).isTarget ? null : "none"));
    nodeLayer
      .selectAll<SVGGElement, ViewNode>("g.node")
      .select<SVGPathElement>("path.node-check")
      .attr("display", (d) => ((byId.get(d.id) ?? d).mastered ? null : "none"));
  }

  // 侧栏拖动 / 窗口大小变化后，重新计算力导向图中心，避免图偏到一侧
  function resize() {
    const nextWidth = svgElement.clientWidth || width;
    const nextHeight = svgElement.clientHeight || height;
    if (Math.abs(nextWidth - width) < 2 && Math.abs(nextHeight - height) < 2) return;
    width = nextWidth;
    height = nextHeight;
    simulation?.force("center", d3.forceCenter(width / 2, height / 2));
    simulation?.alpha(0.25).restart();
  }

  // 对外暴露的方法：设置数据、刷新外观、切换色盲模式、响应尺寸变化
  return { setData, update, setColorBlindMode, resize };
}
