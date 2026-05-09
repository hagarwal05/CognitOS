import React, { useRef, useEffect, useState, useCallback } from 'react';

/**
 * Interactive force-directed network graph rendered on HTML5 Canvas.
 * Nodes = usernames, Edges = correlation links colored by confidence.
 */

const NODE_COLORS = [
  '#818cf8', // indigo
  '#34d399', // emerald
  '#f472b6', // pink
  '#fbbf24', // amber
  '#38bdf8', // sky
];

const NetworkGraph = ({ pairs, clusters, profilesByUsername, onSelectPair, onSelectCluster }) => {
  const canvasRef = useRef(null);
  const animRef = useRef(null);
  const nodesRef = useRef([]);
  const edgesRef = useRef([]);
  const [hoveredNode, setHoveredNode] = useState(null);
  const [hoveredEdge, setHoveredEdge] = useState(null);
  const [selectedNode, setSelectedNode] = useState(null);
  const dragRef = useRef({ dragging: false, node: null, offsetX: 0, offsetY: 0 });

  // Build graph data from props
  useEffect(() => {
    if (!profilesByUsername) return;

    const usernames = Object.keys(profilesByUsername);
    const width = canvasRef.current?.parentElement?.clientWidth || 700;
    const height = 420;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(width, height) * 0.3;

    // Assign cluster colors
    const clusterColorMap = {};
    (clusters || []).forEach((cluster, idx) => {
      cluster.members.forEach(m => {
        clusterColorMap[m] = NODE_COLORS[idx % NODE_COLORS.length];
      });
    });

    // Create nodes in a circle layout
    const nodes = usernames.map((username, i) => {
      const angle = (2 * Math.PI * i) / usernames.length - Math.PI / 2;
      return {
        id: username,
        x: centerX + radius * Math.cos(angle),
        y: centerY + radius * Math.sin(angle),
        vx: 0,
        vy: 0,
        radius: 28 + Math.min(Object.keys(profilesByUsername[username] || {}).length, 30),
        color: clusterColorMap[username] || '#6b7280',
        profileCount: (profilesByUsername[username] || []).length,
      };
    });

    // Create edges from pairs
    const edges = (pairs || []).map(pair => ({
      source: pair.username_a,
      target: pair.username_b,
      score: pair.composite_score,
      evidence: pair.evidence || [],
      pair: pair,
    }));

    nodesRef.current = nodes;
    edgesRef.current = edges;
  }, [pairs, clusters, profilesByUsername]);

  // Get edge color based on confidence score
  const getEdgeColor = (score) => {
    if (score >= 0.6) return { r: 52, g: 211, b: 153, label: 'high' };     // green
    if (score >= 0.35) return { r: 251, g: 191, b: 36, label: 'medium' };   // amber
    return { r: 248, g: 113, b: 113, label: 'low' };                         // red
  };

  // Simple force-directed physics
  const applyForces = useCallback(() => {
    const nodes = nodesRef.current;
    const edges = edgesRef.current;
    if (!nodes.length) return;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const width = canvas.width;
    const height = canvas.height;

    // Repulsion between all nodes
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const dx = nodes[j].x - nodes[i].x;
        const dy = nodes[j].y - nodes[i].y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = 3000 / (dist * dist);
        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;
        nodes[i].vx -= fx;
        nodes[i].vy -= fy;
        nodes[j].vx += fx;
        nodes[j].vy += fy;
      }
    }

    // Attraction along edges (stronger for higher scores)
    for (const edge of edges) {
      const source = nodes.find(n => n.id === edge.source);
      const target = nodes.find(n => n.id === edge.target);
      if (!source || !target) continue;
      const dx = target.x - source.x;
      const dy = target.y - source.y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 1;
      const idealDist = 200 - edge.score * 80; // Higher score = closer
      const force = (dist - idealDist) * 0.005 * (1 + edge.score);
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      source.vx += fx;
      source.vy += fy;
      target.vx -= fx;
      target.vy -= fy;
    }

    // Center gravity
    for (const node of nodes) {
      node.vx += (width / 2 - node.x) * 0.001;
      node.vy += (height / 2 - node.y) * 0.001;
    }

    // Apply velocity with damping
    for (const node of nodes) {
      if (dragRef.current.dragging && dragRef.current.node === node) continue;
      node.vx *= 0.85;
      node.vy *= 0.85;
      node.x += node.vx;
      node.y += node.vy;
      // Keep in bounds
      node.x = Math.max(node.radius + 10, Math.min(width - node.radius - 10, node.x));
      node.y = Math.max(node.radius + 10, Math.min(height - node.radius - 10, node.y));
    }
  }, []);

  // Render loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const resizeCanvas = () => {
      const parent = canvas.parentElement;
      canvas.width = parent.clientWidth;
      canvas.height = 420;
    };
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);

    let time = 0;
    const render = () => {
      time += 0.02;
      applyForces();

      const { width, height } = canvas;
      ctx.clearRect(0, 0, width, height);

      const nodes = nodesRef.current;
      const edges = edgesRef.current;

      // Draw edges
      for (const edge of edges) {
        const source = nodes.find(n => n.id === edge.source);
        const target = nodes.find(n => n.id === edge.target);
        if (!source || !target) continue;

        const edgeColor = getEdgeColor(edge.score);
        const isHovered = hoveredEdge && hoveredEdge.source === edge.source && hoveredEdge.target === edge.target;
        const alpha = isHovered ? 0.9 : 0.3 + edge.score * 0.5;
        const lineWidth = isHovered ? 4 : 1 + edge.score * 3;

        ctx.beginPath();
        ctx.moveTo(source.x, source.y);
        ctx.lineTo(target.x, target.y);
        ctx.strokeStyle = `rgba(${edgeColor.r}, ${edgeColor.g}, ${edgeColor.b}, ${alpha})`;
        ctx.lineWidth = lineWidth;
        ctx.stroke();

        // Edge label (confidence %)
        const midX = (source.x + target.x) / 2;
        const midY = (source.y + target.y) / 2;
        ctx.fillStyle = `rgba(${edgeColor.r}, ${edgeColor.g}, ${edgeColor.b}, ${Math.max(alpha, 0.7)})`;
        ctx.font = 'bold 12px Inter, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(`${(edge.score * 100).toFixed(0)}%`, midX, midY - 10);
      }

      // Draw nodes
      for (const node of nodes) {
        const isHovered = hoveredNode === node.id;
        const isSelected = selectedNode === node.id;
        const pulseRadius = node.radius + Math.sin(time * 2) * 3;
        const drawRadius = isHovered ? node.radius + 6 : (isSelected ? node.radius + 4 : node.radius);

        // Glow effect
        const gradient = ctx.createRadialGradient(node.x, node.y, 0, node.x, node.y, drawRadius * 2);
        gradient.addColorStop(0, node.color + '40');
        gradient.addColorStop(1, 'transparent');
        ctx.beginPath();
        ctx.arc(node.x, node.y, drawRadius * 2, 0, Math.PI * 2);
        ctx.fillStyle = gradient;
        ctx.fill();

        // Pulse ring for high-confidence cluster members
        if (isSelected || isHovered) {
          ctx.beginPath();
          ctx.arc(node.x, node.y, pulseRadius + 8, 0, Math.PI * 2);
          ctx.strokeStyle = node.color + '60';
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        // Node circle
        ctx.beginPath();
        ctx.arc(node.x, node.y, drawRadius, 0, Math.PI * 2);
        ctx.fillStyle = '#1a1a2e';
        ctx.fill();
        ctx.strokeStyle = node.color;
        ctx.lineWidth = isHovered || isSelected ? 3 : 2;
        ctx.stroke();

        // Username label
        ctx.fillStyle = '#e4e4e7';
        ctx.font = `${isHovered ? 'bold ' : ''}13px Inter, sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(node.id, node.x, node.y - 4);

        // Profile count
        ctx.fillStyle = '#a1a1aa';
        ctx.font = '10px Inter, sans-serif';
        ctx.fillText(`${node.profileCount} profiles`, node.x, node.y + 10);
      }

      animRef.current = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animRef.current);
      window.removeEventListener('resize', resizeCanvas);
    };
  }, [hoveredNode, hoveredEdge, selectedNode, applyForces]);

  // Mouse interaction
  const getNodeAt = (x, y) => {
    for (const node of nodesRef.current) {
      const dx = x - node.x;
      const dy = y - node.y;
      if (dx * dx + dy * dy < node.radius * node.radius) return node;
    }
    return null;
  };

  const getEdgeAt = (x, y) => {
    for (const edge of edgesRef.current) {
      const source = nodesRef.current.find(n => n.id === edge.source);
      const target = nodesRef.current.find(n => n.id === edge.target);
      if (!source || !target) continue;
      // Point-to-line-segment distance
      const dx = target.x - source.x;
      const dy = target.y - source.y;
      const len2 = dx * dx + dy * dy;
      if (len2 === 0) continue;
      let t = ((x - source.x) * dx + (y - source.y) * dy) / len2;
      t = Math.max(0, Math.min(1, t));
      const px = source.x + t * dx;
      const py = source.y + t * dy;
      const dist = Math.sqrt((x - px) ** 2 + (y - py) ** 2);
      if (dist < 12) return edge;
    }
    return null;
  };

  const getCanvasCoords = (e) => {
    const rect = canvasRef.current.getBoundingClientRect();
    return {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
    };
  };

  const handleMouseMove = (e) => {
    const { x, y } = getCanvasCoords(e);

    if (dragRef.current.dragging && dragRef.current.node) {
      dragRef.current.node.x = x;
      dragRef.current.node.y = y;
      dragRef.current.node.vx = 0;
      dragRef.current.node.vy = 0;
      return;
    }

    const node = getNodeAt(x, y);
    setHoveredNode(node ? node.id : null);

    if (!node) {
      const edge = getEdgeAt(x, y);
      setHoveredEdge(edge || null);
    } else {
      setHoveredEdge(null);
    }

    canvasRef.current.style.cursor = (node || getEdgeAt(x, y)) ? 'pointer' : 'default';
  };

  const handleMouseDown = (e) => {
    const { x, y } = getCanvasCoords(e);
    const node = getNodeAt(x, y);
    if (node) {
      dragRef.current = { dragging: true, node };
    }
  };

  const handleMouseUp = (e) => {
    if (dragRef.current.dragging && dragRef.current.node) {
      // If barely moved, treat as click
      dragRef.current = { dragging: false, node: null };
      return;
    }
    dragRef.current = { dragging: false, node: null };
  };

  const handleClick = (e) => {
    const { x, y } = getCanvasCoords(e);
    const node = getNodeAt(x, y);
    if (node) {
      setSelectedNode(prev => prev === node.id ? null : node.id);
      // Find which cluster this node belongs to
      const cluster = (clusters || []).find(c => c.members.includes(node.id));
      if (cluster && onSelectCluster) onSelectCluster(cluster);
      return;
    }
    const edge = getEdgeAt(x, y);
    if (edge && onSelectPair) {
      onSelectPair(edge.pair);
    }
  };

  return (
    <div className="network-graph-container">
      <canvas
        ref={canvasRef}
        onMouseMove={handleMouseMove}
        onMouseDown={handleMouseDown}
        onMouseUp={handleMouseUp}
        onClick={handleClick}
        style={{ width: '100%', height: '420px', display: 'block' }}
      />
      <div className="graph-legend">
        <span className="legend-item"><span className="legend-dot" style={{background:'#34d399'}}></span>High (&gt;60%)</span>
        <span className="legend-item"><span className="legend-dot" style={{background:'#fbbf24'}}></span>Medium (35-60%)</span>
        <span className="legend-item"><span className="legend-dot" style={{background:'#f87171'}}></span>Low (&lt;35%)</span>
      </div>
    </div>
  );
};

export default NetworkGraph;
