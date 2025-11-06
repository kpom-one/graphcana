// Graph layout and styling functions ported from old visualizer
import { CONFIG } from './graphConfig.js';

export function getCardsInPlay(graphData, owner) {
  if (!graphData) return [];
  return Object.entries(graphData.nodes)
    .filter(
      ([id, node]) =>
        (node.type === "character" || node.type === "item") &&
        (owner === null || node.owner === owner)
    )
    .map(([id]) => id);
}

export function getCardsInZone(graphData, owner, zoneName) {
  if (!graphData) return [];
  return Object.entries(graphData.nodes)
    .filter(
      ([id, node]) =>
        node.type === "card_in_zone" &&
        node.owner === owner &&
        node.zone === zoneName
    )
    .map(([id]) => id);
}

export function getNodePosition(node, nodeId, graphData) {
  const type = node.type;

  if (type === "turn") {
    return { x: 0, y: CONFIG.layout.turn.y };
  }

  if (type === "player") {
    return {
      x: CONFIG.players[nodeId].x,
      y: CONFIG.layout.players.y,
    };
  }

  if (type === "zone") {
    const owner = node.owner;
    const zoneName = node.zone;

    if (zoneName === "play") {
      // Count characters and items in play
      const playCount = getCardsInPlay(graphData, null).length;
      return { x: 0, y: CONFIG.layout.zones.play.y };
    }

    const x = CONFIG.zoneAbsoluteX[owner][zoneName];
    const y = CONFIG.layout.zones[zoneName].y;
    return { x, y };
  }

  if (type === "character" || type === "item") {
    const owner = node.owner;
    const x = CONFIG.players[owner].x;

    const playCards = getCardsInPlay(graphData, owner);
    const index = playCards.indexOf(nodeId);

    const yStart = CONFIG.layout.playCards.yStart;
    const yEnd = CONFIG.layout.playCards.yEnd;
    const yRange = yEnd - yStart;

    let y;
    if (playCards.length === 1) {
      y = (yStart + yEnd) / 2;
    } else {
      y = yStart + (index * yRange) / (playCards.length - 1);
    }

    return { x, y };
  }

  if (type === "card_in_zone" && node.zone === "hand") {
    const owner = node.owner;
    const x = CONFIG.zoneAbsoluteX[owner]["hand"];

    const handCards = getCardsInZone(graphData, owner, "hand");
    const index = handCards.indexOf(nodeId);

    const yStart = CONFIG.layout.handCards.yStart;
    const yEnd = CONFIG.layout.handCards.yEnd;
    const yRange = yEnd - yStart;

    let y;
    if (handCards.length === 1) {
      y = 0;
    } else {
      y = yStart + (index * yRange) / (handCards.length - 1);
    }

    return { x, y };
  }

  if (type === "potential_play") {
    const owner = node.owner;
    const baseX = CONFIG.zoneAbsoluteX[owner]["hand"];
    const xOffset = CONFIG.layout.potentialCards.xOffset;
    const x = owner === "p1" ? baseX - xOffset : baseX + xOffset;

    const potentialNodes = Object.keys(graphData.nodes).filter(
      (id) =>
        graphData.nodes[id].type === "potential_play" &&
        graphData.nodes[id].owner === owner
    );
    const index = potentialNodes.indexOf(nodeId);

    const yStart = CONFIG.layout.potentialCards.yStart;
    const yEnd = CONFIG.layout.potentialCards.yEnd;
    const yRange = yEnd - yStart;

    let y;
    if (potentialNodes.length === 1) {
      y = 0;
    } else {
      y = yStart + (index * yRange) / (potentialNodes.length - 1);
    }

    return { x, y };
  }

  if (type === "ability") {
    // Position abilities near the center, slightly above play zone
    return { x: 0, y: -100 };
  }

  if (type === "static-effect") {
    const sourceEdge = graphData?.edges.find(
      (e) => e.to === nodeId && e.type === "from_source"
    );

    if (sourceEdge) {
      const sourceNode = graphData.nodes[sourceEdge.from];
      const sourcePos = getNodePosition(sourceNode, sourceEdge.from, graphData);

      const xOffset = sourcePos.x < 0 ? -200 : 200;
      return {
        x: sourcePos.x + xOffset,
        y: sourcePos.y - 50,
      };
    }

    return { x: 0, y: -50 };
  }

  return { x: 0, y: 0 };
}

export function shouldShowNode(node, nodeId) {
  // Filter out seed node
  if (nodeId === "seed") {
    return false;
  }

  if (node.type === "card_in_zone") {
    if (CONFIG.hideNodes.hideCardsInZones.includes(node.zone)) {
      return false;
    }
  }
  return true;
}

export function getNodeStyle(node, nodeId, graphData) {
  const type = node.type;
  let borderColor = CONFIG.nodeColors[type] || "#888";

  let label = nodeId;
  let shape = "box";
  let size = 20;
  let image = null;
  let fontSize = null;

  if (type === "turn") {
    label = `Turn ${node.number}`;
    shape = "dot";
    size = 50;
    fontSize = 24;
  } else if (type === "player") {
    const inkAvailable = node.ink_available || 0;
    const dropsAvailable = node.drops_available || 0;
    label = `${nodeId}\nInk Available: ${inkAvailable}\nInk Drops: ${dropsAvailable}`;
    shape = "box";
    size = 60;
    fontSize = 32;
  } else if (type === "zone") {
    const zoneName = node.zone;
    borderColor = CONFIG.nodeColors.zone[zoneName] || "#888";

    if (zoneName === "lore") {
      const owner = node.owner;
      const playerNode = graphData?.nodes[owner];
      const loreCount = playerNode?.lore || 0;
      label = `LORE\n${loreCount}/20`;
      shape = "box";
      size = 80;
      fontSize = 48;
    } else {
      // For hidden zones (deck, discard, inkwell), use the zone's card_count property
      // For visible zones (hand), count actual card nodes
      let count;
      if (CONFIG.hideNodes.hideCardsInZones.includes(zoneName)) {
        // Use the card_count from the zone node metadata
        count = node.card_count || 0;
      } else {
        // Count visible card nodes
        count = getCardsInZone(graphData, node.owner, zoneName).length;
      }

      // Shortened labels for UI
      const zoneLabels = {
        'hand': 'HAND',
        'inkwell': 'INK',
        'discard': 'DIS',
        'deck': 'DECK'
      };
      label = `${zoneLabels[zoneName] || zoneName.toUpperCase()}\n${count}`;
      shape = "box";
      size = 200;
      fontSize = 56;
    }
  } else if (type === "character" || type === "item") {
    if (node.card_name) {
      label = "";
      shape = "image";
      image = `/card-image/${encodeURIComponent(node.card_name)}`;
      size = 60;
    } else {
      label = `${node.card_name}\n${node.damage}/${node.willpower || "?"}`;
      shape = "box";
      size = 50;
      fontSize = 20;
    }
  } else if (type === "card_in_zone") {
    if (node.card_name) {
      label = "";
      shape = "image";
      image = `/card-image/${encodeURIComponent(node.card_name)}`;
      size = 60;
    } else {
      label = node.card_name;
      shape = "box";
      size = 30;
      fontSize = 16;
    }
  } else if (type === "potential_play") {
    if (node.card_name) {
      label = "";
      shape = "image";
      image = `/card-image/${encodeURIComponent(node.card_name)}`;
      size = 60;
    } else{
      label = node.card_name;
      shape = "box";
      size = 30;
      fontSize = 16;
    }
  } else if (type === "ability") {
    // Make ability nodes much larger
    label = node.ability || "Ability";
    shape = "box";
    size = 100;
    fontSize = 32;
  }

  const nodeStyle = {
    id: nodeId,
    label,
    shape,
    color: {
      border: borderColor,
    },
    borderWidth: 2,
    size,
  };

  if (image) {
    nodeStyle.image = image;
  } else {
    nodeStyle.color.background = borderColor;
    nodeStyle.font = { color: "#000" };
  }

  if (fontSize) {
    nodeStyle.font = nodeStyle.font || {};
    nodeStyle.font.size = fontSize;
  }

  if ((type === "character" || type === "item") && node.exerted) {
    nodeStyle.opacity = 0.4;
    nodeStyle.color.border = "#333";
  }

  if (type === "potential_play") {
    nodeStyle.opacity = 0.5;
    nodeStyle.borderDashes = [5, 5];
  }

  return nodeStyle;
}

export function getEdgeStyle(edge, edgeId, hiddenEdgeTypes = new Set()) {
  const edgeType = edge.type;
  const style = CONFIG.edges[edgeType] || {
    color: "#666",
    width: 1,
    dashes: false,
  };

  const hidden = hiddenEdgeTypes.has(edgeType);

  // Build tooltip
  let tooltip = `${edgeType}: ${edge.from} → ${edge.to}`;
  if (edge.action_line) {
    tooltip += `\n\nLog line:\n${edge.action_line}`;
  }

  const edgeStyle = {
    id: edgeId,
    from: edge.from,
    to: edge.to,
    color: { color: style.color },
    width: style.width,
    dashes: style.dashes,
    arrows: "to",
    hidden: hidden,
    title: tooltip,
  };

  if (edgeType === "could_have") {
    edgeStyle.color = {
      color: style.color,
      opacity: 0.3,
    };
  }

  if (edgeType === "can_be_sung") {
    edgeStyle.smooth = {
      enabled: true,
      type: "curvedCW",
      roundness: 0.2,
    };
  } else if (edgeType === "can_play") {
    edgeStyle.smooth = {
      enabled: true,
      type: "curvedCCW",
      roundness: 0.2,
    };
  }

  return edgeStyle;
}
