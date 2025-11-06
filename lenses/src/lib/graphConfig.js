// Graph visualization configuration ported from old visualizer

export const CONFIG = {
  // Static node positions
  layout: {
    turn: { y: 300 },
    players: { y: 325 },  // Moved down 75px from 250
    zones: {
      deck: { y: 600 },
      hand: { y: 600 },
      discard: { y: 600 },
      inkwell: { y: 600 },
      play: { y: 0 },
      lore: { y: -800 },
    },
    handCards: {
      yStart: -800,
      yEnd: 300,
    },
    playCards: {
      yStart: -800,
      yEnd: 150,
    },
    potentialCards: {
      yStart: -800,
      yEnd: 300,
      xOffset: 200,
    },
  },

  // Player horizontal positions
  players: {
    p1: { x: -350 },
    p2: { x: 350 },
  },

  // Zone positions (absolute X positions) - equal spacing for 8 zones
  // Total span: -875 to 875 (1750px), spacing: 250px between centers
  zoneAbsoluteX: {
    p1: {
      hand: -875,    // Far left
      inkwell: -625,
      discard: -375,
      deck: -125,
      lore: -150,
    },
    p2: {
      deck: 125,
      discard: 375,
      inkwell: 625,
      hand: 875,     // Far right
      lore: 150,
    },
  },

  // Edge styles by type
  edges: {
    owned_by: { color: "#666", width: 1, dashes: false },
    in_zone: { color: "#444", width: 1, dashes: true },
    can_quest: { color: "green", width: 2, dashes: true },
    can_challenge: { color: "red", width: 2, dashes: true },
    can_ink: { color: "orange", width: 2, dashes: true },
    can_play: { color: "blue", width: 2, dashes: true },
    can_sing: { color: "#888", width: 1, dashes: true },
    can_be_sung: { color: "purple", width: 2, dashes: true },
    triggered: { color: "#9d4aff", width: 2, dashes: false },
    could_have: { color: "#ddd", width: 1, dashes: [2, 4] },
  },

  // Node colors by type (border colors)
  nodeColors: {
    turn: "lightcoral",
    player: "lightblue",
    zone: {
      deck: "cornflowerblue",
      discard: "purple",
      hand: "lightgreen",
      inkwell: "gold",
      lore: "lightcoral",
    },
    character: "lightgreen",
    item: "gold",
    ability: "#ff4aff",
    "static-effect": "#4affff",
    card_in_zone: "#666",
    potential_play: "#888",
  },

  // Nodes to hide (filter out)
  hideNodes: {
    hideCardsInZones: ["deck", "discard", "inkwell"],
  },

  // Graph vis.js options
  visOptions: {
    physics: false,
    interaction: {
      hover: true,
      hoverConnectedEdges: false,
      tooltipDelay: 300,
    },
    nodes: {
      font: {
        color: "#e0e0e0",
        size: 24,
      },
      imagePadding: 0,
      shapeProperties: {
        useBorderWithImage: false,
        useImageSize: false,
      },
    },
    edges: {
      smooth: {
        enabled: true,
        type: "continuous",
      },
      selectionWidth: 3,
      hoverWidth: 3,
    },
    // Enable tooltips for edges
    tooltip: {
      enabled: true,
      delay: 300,
    },
    // High DPI rendering for crisp images on retina displays
    autoResize: true,
    height: '100%',
    width: '100%',
  },
};
