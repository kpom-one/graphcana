<script>
  import { onMount, onDestroy } from 'svelte';
  import { generateMetagraph } from '../../lib/api.js';
  import * as THREE from 'three';
  import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
  import * as d3 from 'd3';
  import {
    getNodePosition,
    shouldShowNode,
    getNodeStyle,
    getEdgeStyle,
  } from '../../lib/graphLayout.js';

  export let graphState;
  export let gameDetails;
  export let selectedLine;

  let container;
  let scene, camera, renderer, controls;
  let metagraph = null;
  let loading = false;
  let error = null;

  // Navigation
  let currentLine = 0;
  let maxLine = 0;
  let isPlaying = false;
  let playbackSpeed = 500; // ms per line

  // View controls
  let showUnexplored = false;
  let floorHeight = 150; // Spacing between floors
  let hoveredFloor = null;
  let selectedFloor = null;
  let testMode = false; // Disable test mode - use real metagraph data
  let cardNameFilter = ''; // Filter to show only specific cards by name

  // Raycasting for mouseover
  let raycaster, mouse;
  let hoveredObject = null;
  let tooltipVisible = false;
  let tooltipContent = '';
  let tooltipX = 0;
  let tooltipY = 0;

  // Track node positions for vertical edge rendering
  // Map<lineNum, Map<nodeId, {x, y, z}>>
  let nodePositionsByFloor = new Map();

  // Tower container for sliding
  let towerGroup = null;
  let towerYOffset = 0; // How much the tower has been slid vertically

  // Keyboard controls - WASD for camera, arrows for tower
  let keys = {
    w: false,
    a: false,
    s: false,
    d: false,
    space: false,
    arrowUp: false,
    arrowDown: false,
    shift: false
  };
  const scrollSpeed = 5;
  const fastScrollSpeed = 15;
  const cameraMoveSpeed = 10;
  const cameraMoveSpeedFast = 30;

  onMount(() => {
    initThreeJS();
    if (testMode) {
      buildTestVisualization();
    } else if (gameDetails) {
      loadMetagraph();
    }
  });

  onDestroy(() => {
    if (renderer) {
      renderer.domElement.removeEventListener('mousemove', onMouseMove);
      renderer.domElement.removeEventListener('click', onMouseClick);
      renderer.domElement.removeEventListener('wheel', onMouseWheel);
      renderer.dispose();
    }
    if (controls) {
      controls.dispose();
    }
    window.removeEventListener('keydown', onKeyDown);
    window.removeEventListener('keyup', onKeyUp);
    window.removeEventListener('resize', onWindowResize);
  });

  // Reload when game changes
  $: if (gameDetails) {
    loadMetagraph();
  }

  // Update visualization when line changes or filter changes
  $: if (metagraph && scene && currentLine !== undefined) {
    updateVisualization();
  }
  $: if (metagraph && scene && cardNameFilter !== undefined) {
    updateVisualization();
  }

  function initThreeJS() {
    if (!container) return;

    // Scene
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0a0a);

    // Camera - Fixed isometric angle (~25 degrees)
    camera = new THREE.PerspectiveCamera(
      50,
      container.clientWidth / container.clientHeight,
      0.1,
      5000
    );
    // Position camera at isometric angle (closer for better visibility)
    const distance = 600; // Reduced from 800 to zoom in
    const angle = 25 * (Math.PI / 180); // 25 degrees
    camera.position.set(
      distance * Math.cos(angle),
      distance * Math.sin(angle) * 1.5,
      distance * 0.8
    );
    camera.lookAt(0, 0, 0);

    // Renderer
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(renderer.domElement);

    // Controls - Allow rotation and zoom
    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.05;
    controls.enableRotate = true; // Allow rotation with mouse
    controls.enablePan = false; // Disable pan (we use WASD)
    controls.target.set(0, 0, 0);
    controls.minPolarAngle = Math.PI / 8; // Limit to not go below ~22 degrees
    controls.maxPolarAngle = Math.PI / 3; // Limit to not go above ~60 degrees

    // Lighting - brighter for card visibility
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.9);
    scene.add(ambientLight);

    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.7);
    directionalLight.position.set(100, 200, 100);
    scene.add(directionalLight);

    // Add another light from below to illuminate cards on floor
    const bottomLight = new THREE.DirectionalLight(0xffffff, 0.4);
    bottomLight.position.set(0, -100, 0);
    scene.add(bottomLight);

    // Grid helper
    const gridHelper = new THREE.GridHelper(1500, 20, 0x444444, 0x222222);
    gridHelper.position.y = -floorHeight;
    scene.add(gridHelper);

    // Raycaster for mouseover
    raycaster = new THREE.Raycaster();
    mouse = new THREE.Vector2();

    // Mouse event listeners
    renderer.domElement.addEventListener('mousemove', onMouseMove);
    renderer.domElement.addEventListener('click', onMouseClick);
    renderer.domElement.addEventListener('wheel', onMouseWheel, { passive: false });

    // Keyboard event listeners
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);

    // Create tower container group
    towerGroup = new THREE.Group();
    scene.add(towerGroup);

    // Animation loop
    animate();

    // Handle resize
    window.addEventListener('resize', onWindowResize);
  }

  function onWindowResize() {
    if (!container || !camera || !renderer) return;
    camera.aspect = container.clientWidth / container.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth, container.clientHeight);
  }

  function animate() {
    if (!renderer || !scene || !camera || !controls) return;
    requestAnimationFrame(animate);

    // Apply camera and tower movement
    updateCameraMovement();
    updateTowerPosition();

    controls.update();
    renderer.render(scene, camera);
  }

  function updateCameraMovement() {
    if (!camera || !controls) return;

    const speed = keys.shift ? cameraMoveSpeedFast : cameraMoveSpeed;

    // WASD moves camera horizontally (keeping same angle)
    const direction = new THREE.Vector3();
    const right = new THREE.Vector3();

    // Get forward direction (projected to XZ plane)
    camera.getWorldDirection(direction);
    direction.y = 0;
    direction.normalize();

    // Get right direction
    right.crossVectors(direction, new THREE.Vector3(0, 1, 0)).normalize();

    // W/S - move forward/back
    if (keys.w) {
      camera.position.addScaledVector(direction, speed);
      controls.target.addScaledVector(direction, speed);
    }
    if (keys.s) {
      camera.position.addScaledVector(direction, -speed);
      controls.target.addScaledVector(direction, -speed);
    }

    // A/D - strafe left/right
    if (keys.a) {
      camera.position.addScaledVector(right, -speed);
      controls.target.addScaledVector(right, -speed);
    }
    if (keys.d) {
      camera.position.addScaledVector(right, speed);
      controls.target.addScaledVector(right, speed);
    }

    // Space - move up
    if (keys.space) {
      camera.position.y += speed;
      controls.target.y += speed;
    }
  }

  function updateTowerPosition() {
    if (!towerGroup) return;

    const speed = keys.shift ? fastScrollSpeed : scrollSpeed;

    // Arrow Down scrolls tower down (shows higher floors)
    if (keys.arrowDown) {
      towerYOffset -= speed;
    }
    // Arrow Up scrolls tower up (shows lower floors)
    if (keys.arrowUp) {
      towerYOffset += speed;
    }

    // Apply offset to tower
    towerGroup.position.y = towerYOffset;
  }

  function onMouseWheel(event) {
    event.preventDefault();

    // Scroll tower vertically
    const delta = event.deltaY;
    towerYOffset -= delta * 0.5;

    if (towerGroup) {
      towerGroup.position.y = towerYOffset;
    }
  }

  function onKeyDown(event) {
    switch (event.key.toLowerCase()) {
      case 'w': keys.w = true; break;
      case 'a': keys.a = true; break;
      case 's': keys.s = true; break;
      case 'd': keys.d = true; break;
      case ' ': keys.space = true; event.preventDefault(); break;
      case 'shift': keys.shift = true; break;
      case 'arrowup': keys.arrowUp = true; event.preventDefault(); break;
      case 'arrowdown': keys.arrowDown = true; event.preventDefault(); break;
    }
  }

  function onKeyUp(event) {
    switch (event.key.toLowerCase()) {
      case 'w': keys.w = false; break;
      case 'a': keys.a = false; break;
      case 's': keys.s = false; break;
      case 'd': keys.d = false; break;
      case ' ': keys.space = false; break;
      case 'shift': keys.shift = false; break;
      case 'arrowup': keys.arrowUp = false; break;
      case 'arrowdown': keys.arrowDown = false; break;
    }
  }

  function buildTestVisualization() {
    if (!towerGroup) {
      setTimeout(buildTestVisualization, 100);
      return;
    }

    // Use actual game state if available, otherwise use simple test
    if (testMode) {
      createSimpleTestFloors();
    }
  }

  function createSimpleTestFloors() {
    // Create test floors A, B, C, D, E with simple nodes
    const floors = [
      { name: 'A', level: 0, nodes: [
        { id: 'node1', x: -50, z: 0, color: 0x4a90e2, label: 'Start' },
        { id: 'node2', x: 50, z: 0, color: 0xe2774a, label: 'P1' }
      ]},
      { name: 'B', level: 1, nodes: [
        { id: 'node1', x: -50, z: 0, color: 0x4a90e2, label: 'Start' },
        { id: 'node2', x: 50, z: 0, color: 0xe2774a, label: 'P1' },
        { id: 'node3', x: 0, z: 50, color: 0xe2d24a, label: 'New' }
      ]},
      { name: 'C', level: 2, nodes: [
        { id: 'node1', x: -50, z: 0, color: 0x4a90e2, label: 'Start' },
        { id: 'node2', x: 50, z: 0, color: 0xe2774a, label: 'P1' },
        { id: 'node3', x: 0, z: 50, color: 0xe2d24a, label: 'New' },
        { id: 'node4', x: 0, z: -50, color: 0x6a4ae2, label: 'Item' }
      ]},
      { name: 'D', level: 3, nodes: [
        { id: 'node1', x: -50, z: 0, color: 0x4a90e2, label: 'Start' },
        { id: 'node2', x: 50, z: 0, color: 0xe2774a, label: 'P1' },
        { id: 'node3', x: 0, z: 50, color: 0xe2d24a, label: 'New' },
        { id: 'node4', x: 0, z: -50, color: 0x6a4ae2, label: 'Item' }
      ]},
      { name: 'E', level: 4, nodes: [
        { id: 'node1', x: -50, z: 0, color: 0x4a90e2, label: 'Start' },
        { id: 'node3', x: 0, z: 50, color: 0xe2d24a, label: 'New' },
        { id: 'node4', x: 0, z: -50, color: 0x6a4ae2, label: 'Item' }
      ]}
    ];

    floors.forEach(floor => {
      const floorGroup = createTestFloor(floor);
      towerGroup.add(floorGroup);
    });

    // Add vertical edges
    createTestEdges(floors);
  }

  function createTestFloor(floorData) {
    const floorGroup = new THREE.Group();
    const yPos = floorData.level * floorHeight;
    floorGroup.position.y = yPos;

    // Create floor plane
    const floorSize = 300;
    const floorGeometry = new THREE.PlaneGeometry(floorSize, floorSize);
    const floorMaterial = new THREE.MeshLambertMaterial({
      color: 0x1a1a1a,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.3
    });
    const floorMesh = new THREE.Mesh(floorGeometry, floorMaterial);
    floorMesh.rotation.x = -Math.PI / 2;
    floorGroup.add(floorMesh);

    // Add floor label
    const floorLabel = createTextSprite(`Floor ${floorData.name}`, 100);
    floorLabel.position.set(-180, 0, 0);
    floorGroup.add(floorLabel);

    // Add nodes
    floorData.nodes.forEach(node => {
      const nodeGeometry = new THREE.SphereGeometry(8, 16, 16);
      const nodeMaterial = new THREE.MeshLambertMaterial({ color: node.color });
      const nodeMesh = new THREE.Mesh(nodeGeometry, nodeMaterial);
      nodeMesh.position.set(node.x, 10, node.z);
      nodeMesh.userData = {
        type: 'test_node',
        nodeId: node.id,
        label: node.label,
        floor: floorData.name
      };
      floorGroup.add(nodeMesh);

      // Add label
      const label = createTextSprite(node.label, 20);
      label.position.set(node.x, 25, node.z);
      floorGroup.add(label);

      // Add edges between nodes on same floor
      if (floorData.nodes.indexOf(node) > 0) {
        const prevNode = floorData.nodes[floorData.nodes.indexOf(node) - 1];
        const edgeGeometry = new THREE.BufferGeometry().setFromPoints([
          new THREE.Vector3(prevNode.x, 5, prevNode.z),
          new THREE.Vector3(node.x, 5, node.z)
        ]);
        const edgeMaterial = new THREE.LineBasicMaterial({
          color: 0x666666,
          transparent: true,
          opacity: 0.5
        });
        const edge = new THREE.Line(edgeGeometry, edgeMaterial);
        floorGroup.add(edge);
      }
    });

    return floorGroup;
  }

  function createTestEdges(floors) {
    // Draw vertical edges between matching nodes on consecutive floors
    for (let i = 0; i < floors.length - 1; i++) {
      const currentFloor = floors[i];
      const nextFloor = floors[i + 1];

      currentFloor.nodes.forEach(currentNode => {
        const matchingNode = nextFloor.nodes.find(n => n.id === currentNode.id);
        if (matchingNode) {
          const fromY = currentFloor.level * floorHeight + 10;
          const toY = nextFloor.level * floorHeight + 10;

          const points = [
            new THREE.Vector3(currentNode.x, fromY, currentNode.z),
            new THREE.Vector3(matchingNode.x, toY, matchingNode.z)
          ];

          const geometry = new THREE.BufferGeometry().setFromPoints(points);
          const material = new THREE.LineBasicMaterial({
            color: currentNode.color,
            transparent: true,
            opacity: 0.4,
            linewidth: 2
          });
          const line = new THREE.Line(geometry, material);
          line.userData = {
            type: 'vertical_edge',
            nodeId: currentNode.id,
            fromFloor: currentFloor.name,
            toFloor: nextFloor.name
          };
          towerGroup.add(line);
        }
      });
    }
  }

  async function loadMetagraph() {
    if (!gameDetails || !gameDetails.seed) return;

    loading = true;
    error = null;

    try {
      const data = await generateMetagraph(gameDetails.seed, {
        include_full_state: true,
        include_unexplored: showUnexplored
      });

      metagraph = data;

      // Find max line across all nodes
      maxLine = 0;
      Object.values(data.nodes).forEach(node => {
        node.reached_by.forEach(reach => {
          if (reach.line_index > maxLine) {
            maxLine = reach.line_index;
          }
        });
      });

      currentLine = maxLine; // Start at the end

      buildSkyscraper();
    } catch (err) {
      console.error('Failed to load metagraph:', err);
      error = err.message;
    } finally {
      loading = false;
    }
  }

  function buildSkyscraper() {
    if (!metagraph || !scene || !towerGroup) return;

    // Clear tower contents and node position tracking
    towerGroup.clear();
    nodePositionsByFloor.clear();

    // Group nodes by line number
    const nodesByLine = new Map();

    Object.entries(metagraph.nodes).forEach(([hash, node]) => {
      node.reached_by.forEach(reach => {
        const lineNum = reach.line_index;
        if (lineNum <= currentLine) {
          if (!nodesByLine.has(lineNum)) {
            nodesByLine.set(lineNum, []);
          }
          nodesByLine.get(lineNum).push({ hash, node, reach });
        }
      });
    });

    // Create floors for each line using proper game state layout
    Array.from(nodesByLine.entries()).sort((a, b) => a[0] - b[0]).forEach(([lineNum, states]) => {
      // Use the first state's game_state for this floor
      if (states.length > 0 && states[0].node.game_state) {
        const floor = createGameStateFloor(lineNum, states[0].node.game_state, states[0].hash);
        towerGroup.add(floor);
      }
    });

    // Create vertical edges between floors
    createVerticalEdgesForMetagraph(nodesByLine);
  }

  function createGameStateFloor(lineNum, gameState, stateHash) {
    const floorGroup = new THREE.Group();
    const yPos = lineNum * floorHeight;
    floorGroup.position.y = yPos;
    floorGroup.userData = { type: 'floor', lineNum, stateHash };

    // Initialize position tracking for this floor
    if (!nodePositionsByFloor.has(lineNum)) {
      nodePositionsByFloor.set(lineNum, new Map());
    }
    const floorPositions = nodePositionsByFloor.get(lineNum);

    // Create semi-transparent floor plane
    const floorSize = 1200; // Increased from 800 to accommodate larger cards
    const floorGeometry = new THREE.PlaneGeometry(floorSize, floorSize);
    const floorMaterial = new THREE.MeshLambertMaterial({
      color: 0x1a1a1a,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.2
    });
    const floorMesh = new THREE.Mesh(floorGeometry, floorMaterial);
    floorMesh.rotation.x = -Math.PI / 2;
    floorGroup.add(floorMesh);

    // Add colored zone overlays (scaled by 0.5 to match node positioning)
    // P1 hand zone (darker blue)
    const p1HandZone = new THREE.Mesh(
      new THREE.PlaneGeometry(200, 550), // width x height in 3D space
      new THREE.MeshBasicMaterial({
        color: 0x1a3a5a, // dark blue
        transparent: true,
        opacity: 0.15,
        side: THREE.DoubleSide
      })
    );
    p1HandZone.rotation.x = -Math.PI / 2;
    p1HandZone.position.set(-875 * 0.5, 0.05, -(-800 + 300) / 2 * 0.5); // x, y, z
    floorGroup.add(p1HandZone);

    // P2 hand zone (darker red)
    const p2HandZone = new THREE.Mesh(
      new THREE.PlaneGeometry(200, 550),
      new THREE.MeshBasicMaterial({
        color: 0x5a1a1a, // dark red
        transparent: true,
        opacity: 0.15,
        side: THREE.DoubleSide
      })
    );
    p2HandZone.rotation.x = -Math.PI / 2;
    p2HandZone.position.set(875 * 0.5, 0.05, -(-800 + 300) / 2 * 0.5);
    floorGroup.add(p2HandZone);

    // P1 play zone (light blue)
    const p1PlayZone = new THREE.Mesh(
      new THREE.PlaneGeometry(250, 475), // play area
      new THREE.MeshBasicMaterial({
        color: 0x4a90e2, // light blue
        transparent: true,
        opacity: 0.1,
        side: THREE.DoubleSide
      })
    );
    p1PlayZone.rotation.x = -Math.PI / 2;
    p1PlayZone.position.set(-350 * 0.5, 0.05, -(-800 + 150) / 2 * 0.5);
    floorGroup.add(p1PlayZone);

    // P2 play zone (light pink/red)
    const p2PlayZone = new THREE.Mesh(
      new THREE.PlaneGeometry(250, 475),
      new THREE.MeshBasicMaterial({
        color: 0xe2774a, // light orange/pink
        transparent: true,
        opacity: 0.1,
        side: THREE.DoubleSide
      })
    );
    p2PlayZone.rotation.x = -Math.PI / 2;
    p2PlayZone.position.set(350 * 0.5, 0.05, -(-800 + 150) / 2 * 0.5);
    floorGroup.add(p2PlayZone);

    // Add floor label
    const floorLabel = createTextSprite(`Line ${lineNum}`, 80);
    floorLabel.position.set(-650, 0, 0); // Moved further out for larger floor
    floorGroup.add(floorLabel);

    // Render game nodes using GraphTab layout
    Object.entries(gameState.nodes || {}).forEach(([nodeId, nodeData]) => {
      if (!shouldShowNode(nodeData, nodeId)) return;

      // Apply card name filter if set
      if (cardNameFilter && nodeData.card_name) {
        const filterLower = cardNameFilter.toLowerCase();
        const cardNameLower = nodeData.card_name.toLowerCase();
        if (!cardNameLower.includes(filterLower)) {
          return; // Skip this card - doesn't match filter
        }
      }

      const pos = getNodePosition(nodeData, nodeId, gameState);
      const style = getNodeStyle(nodeData, nodeId, gameState);

      // Convert 2D position to 3D (x, z are horizontal, y is up from floor)
      const nodeX = pos.x * 0.5; // Scale down from vis.js coords
      const nodeZ = -pos.y * 0.5; // Flip Y to Z and scale

      // Check if this node should be a card image
      const isCard = style.image && (nodeData.type === 'character' || nodeData.type === 'item' ||
                                     nodeData.type === 'card_in_zone' || nodeData.type === 'potential_play');

      let nodeMesh;
      let nodeSize;

      if (isCard) {
        // Create flat card with image texture
        const cardWidth = 40; // Width of card (increased from 15 for visibility)
        const cardHeight = 56; // Height of card (standard card ratio ~1.4)
        nodeSize = cardWidth;

        const cardGeometry = new THREE.PlaneGeometry(cardWidth, cardHeight);

        // Start with a bright colored base material (doesn't need lighting)
        const nodeColor = style.color?.border ? parseInt(style.color.border.replace('#', '0x')) : 0x4a90e2;
        const cardMaterial = new THREE.MeshBasicMaterial({
          color: nodeColor,
          transparent: style.opacity !== undefined,
          opacity: style.opacity || 1.0,
          side: THREE.DoubleSide
        });

        // Load card image as texture (async)
        if (style.image) {
          const textureLoader = new THREE.TextureLoader();
          // Use crossOrigin to handle the redirect properly
          textureLoader.crossOrigin = 'anonymous';
          textureLoader.load(
            style.image,
            (texture) => {
              // Success - apply texture
              cardMaterial.map = texture;
              cardMaterial.color.setHex(0xffffff); // Reset to white so texture shows true colors
              cardMaterial.needsUpdate = true;
            },
            undefined,
            (error) => {
              // Error loading - keep the colored fallback
              console.warn(`Failed to load card image: ${style.image}`, error);
            }
          );
        }

        nodeMesh = new THREE.Mesh(cardGeometry, cardMaterial);

        // Rotate to lay flat on floor (horizontal)
        nodeMesh.rotation.x = -Math.PI / 2;
        nodeMesh.position.set(nodeX, 0.1, nodeZ); // Just above floor

      } else {
        // Create sphere for non-card nodes (players, zones, turn, etc.)
        const nodeY = 5; // Height above floor
        nodeSize = (style.size || 20) * 0.15;
        const nodeGeometry = new THREE.SphereGeometry(nodeSize, 16, 16);
        const nodeColor = style.color?.border ? parseInt(style.color.border.replace('#', '0x')) : 0x888888;
        const nodeMaterial = new THREE.MeshLambertMaterial({
          color: nodeColor,
          transparent: style.opacity !== undefined,
          opacity: style.opacity || 1.0
        });
        nodeMesh = new THREE.Mesh(nodeGeometry, nodeMaterial);
        nodeMesh.position.set(nodeX, nodeY, nodeZ);

        // Add label for non-card nodes
        if (style.label && (nodeData.type === 'player' || nodeData.type === 'turn' || nodeData.type === 'zone')) {
          const label = createTextSprite(style.label, 20);
          label.position.set(nodeX, nodeY + nodeSize + 5, nodeZ);
          floorGroup.add(label);
        }
      }

      nodeMesh.userData = {
        type: 'game_node',
        nodeId,
        nodeData,
        lineNum,
        stateHash,
        label: style.label,
        isCard
      };
      floorGroup.add(nodeMesh);

      // Store position for vertical edges, including instance_id for tracking
      const edgeY = isCard ? 0.1 : 5; // Cards are on floor, spheres are elevated
      // For cards in zones, instance_id is a property. For cards in play, nodeId IS the instance_id
      const trackingId = nodeData.instance_id || (nodeData.type === 'character' || nodeData.type === 'item' ? nodeId : null);
      floorPositions.set(nodeId, {
        x: nodeX,
        y: yPos + edgeY,
        z: nodeZ,
        instance_id: trackingId // Track card instances across zones
      });
    });

    // Render edges between nodes on this floor
    const visibleNodeIds = new Set(Object.keys(gameState.nodes || {}).filter(nodeId =>
      shouldShowNode(gameState.nodes[nodeId], nodeId)
    ));

    (gameState.edges || []).forEach((edge, idx) => {
      if (!visibleNodeIds.has(edge.from) || !visibleNodeIds.has(edge.to)) return;

      const fromPos = floorPositions.get(edge.from);
      const toPos = floorPositions.get(edge.to);
      if (!fromPos || !toPos) return;

      const edgeStyle = getEdgeStyle(edge, `edge-${idx}`);
      if (edgeStyle.hidden) return;

      const points = [
        new THREE.Vector3(fromPos.x, 3, fromPos.z), // Slightly below nodes
        new THREE.Vector3(toPos.x, 3, toPos.z)
      ];

      const geometry = new THREE.BufferGeometry().setFromPoints(points);
      const edgeColor = edgeStyle.color?.color ? parseInt(edgeStyle.color.color.replace('#', '0x')) : 0x666666;
      const material = new THREE.LineBasicMaterial({
        color: edgeColor,
        transparent: true,
        opacity: 0.6,
        linewidth: edgeStyle.width || 1
      });
      const line = new THREE.Line(geometry, material);
      line.userData = { type: 'floor_edge', edge, lineNum };
      floorGroup.add(line);
    });

    return floorGroup;
  }

  function createVerticalEdgesForMetagraph(nodesByLine) {
    // Draw vertical edges between matching game nodes on consecutive floors
    // Now matches by instance_id to track cards across zone transitions
    const lineNumbers = Array.from(nodesByLine.keys()).sort((a, b) => a - b);

    for (let i = 0; i < lineNumbers.length - 1; i++) {
      const currentLine = lineNumbers[i];
      const nextLine = lineNumbers[i + 1];

      const currentFloorPositions = nodePositionsByFloor.get(currentLine);
      const nextFloorPositions = nodePositionsByFloor.get(nextLine);

      if (!currentFloorPositions || !nextFloorPositions) continue;

      // Build instance_id lookup maps for both floors
      const currentByInstanceId = new Map();
      const nextByInstanceId = new Map();

      currentFloorPositions.forEach((pos, nodeId) => {
        const instanceId = pos.instance_id;
        if (instanceId) {
          currentByInstanceId.set(instanceId, { nodeId, pos });
        }
      });

      nextFloorPositions.forEach((pos, nodeId) => {
        const instanceId = pos.instance_id;
        if (instanceId) {
          nextByInstanceId.set(instanceId, { nodeId, pos });
        }
      });

      // Match nodes by instance_id across floors
      currentByInstanceId.forEach((fromData, instanceId) => {
        if (nextByInstanceId.has(instanceId)) {
          const toData = nextByInstanceId.get(instanceId);
          const fromPos = fromData.pos;
          const toPos = toData.pos;

          // Draw vertical edge (explored path)
          const points = [
            new THREE.Vector3(fromPos.x, fromPos.y, fromPos.z),
            new THREE.Vector3(toPos.x, toPos.y, toPos.z)
          ];

          const geometry = new THREE.BufferGeometry().setFromPoints(points);
          const material = new THREE.LineBasicMaterial({
            color: 0x4aE24a, // Green for explored
            transparent: true,
            opacity: 0.5,
            linewidth: 2
          });
          const line = new THREE.Line(geometry, material);
          line.userData = {
            type: 'vertical_edge',
            instance_id: instanceId,
            fromNodeId: fromData.nodeId,
            toNodeId: toData.nodeId,
            fromLine: currentLine,
            toLine: nextLine,
            explored: true
          };
          towerGroup.add(line);
        }
      });
    }
  }

  function renderGameNodesOnFloor(floorGroup, gameState, lineNum, stateHash) {
    // Simple grid layout for game nodes
    const nodeTypes = {
      player: { color: 0x4a90e2, size: 8, positions: [] },
      character: { color: 0xe2774a, size: 6, positions: [] },
      item: { color: 0xe2d24a, size: 5, positions: [] },
      zone: { color: 0x6a4ae2, size: 4, positions: [] },
      turn: { color: 0xff9d4a, size: 5, positions: [] }
    };

    // Collect nodes by type
    Object.entries(gameState.nodes).forEach(([nodeId, nodeData]) => {
      const nodeType = nodeData.type;
      if (nodeTypes[nodeType]) {
        nodeTypes[nodeType].positions.push({ nodeId, nodeData });
      }
    });

    // Initialize position tracking for this floor
    if (!nodePositionsByFloor.has(lineNum)) {
      nodePositionsByFloor.set(lineNum, new Map());
    }
    const floorPositions = nodePositionsByFloor.get(lineNum);

    // Layout nodes in a simple grid
    let currentX = -120;
    let currentY = -80;
    const spacing = 30;

    Object.entries(nodeTypes).forEach(([typeName, typeInfo]) => {
      typeInfo.positions.forEach(({ nodeId, nodeData }) => {
        // Create node sphere
        const nodeGeometry = new THREE.SphereGeometry(typeInfo.size, 12, 12);
        const nodeMaterial = new THREE.MeshLambertMaterial({ color: typeInfo.color });
        const nodeMesh = new THREE.Mesh(nodeGeometry, nodeMaterial);

        // Position on floor (XZ plane), Y is height above floor
        nodeMesh.position.set(currentX, 10, currentY);
        nodeMesh.userData = {
          type: 'game_node',
          nodeType: typeName,
          nodeId,
          nodeData,
          lineNum,
          stateHash
        };

        floorGroup.add(nodeMesh);

        // Store position for vertical edge rendering (local to floor + floor's Y position)
        const floorYPos = lineNum * floorHeight;
        floorPositions.set(nodeId, {
          x: currentX,
          y: floorYPos + 10, // Floor Y position + node's local Y offset
          z: currentY
        });

        // Add small label for important nodes (above the sphere)
        if (typeName === 'player' || typeName === 'character') {
          const label = createTextSprite(nodeId.split(':')[1] || nodeId, 15);
          label.position.set(currentX, 20, currentY); // Higher Y position to be above sphere
          floorGroup.add(label);
        }

        // Move to next position
        currentX += spacing;
        if (currentX > 120) {
          currentX = -120;
          currentY += spacing;
        }
      });
    });

    // Render edges between nodes on this floor
    if (gameState.edges) {
      gameState.edges.slice(0, 20).forEach(edge => { // Limit edges for first pass
        const fromNodeId = edge.from;
        const toNodeId = edge.to;

        // Find positions (simplified - just connect centers for now)
        // In full version, we'd track actual positions
        const edgeGeometry = new THREE.BufferGeometry().setFromPoints([
          new THREE.Vector3(0, 5, 0),
          new THREE.Vector3(10, 5, 10)
        ]);

        const edgeMaterial = new THREE.LineBasicMaterial({
          color: 0x666666,
          transparent: true,
          opacity: 0.3
        });

        const edgeLine = new THREE.Line(edgeGeometry, edgeMaterial);
        floorGroup.add(edgeLine);
      });
    }
  }

  function createFloor(lineNum, states) {
    const floorGroup = new THREE.Group();
    floorGroup.userData = { type: 'floor', lineNum, states };

    // Position floor on Y axis (vertically stacked)
    const yPos = lineNum * floorHeight;
    floorGroup.position.y = yPos;

    // Create floor plane (horizontal)
    const floorSize = 300;
    const floorGeometry = new THREE.PlaneGeometry(floorSize, floorSize);
    const floorMaterial = new THREE.MeshLambertMaterial({
      color: 0x1a1a1a,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.3
    });
    const floorMesh = new THREE.Mesh(floorGeometry, floorMaterial);
    // Rotate to be horizontal (lying flat on XZ plane)
    floorMesh.rotation.x = -Math.PI / 2;
    floorGroup.add(floorMesh);

    // Render sample game nodes from each state on this floor
    // For first pass, just take the first state and render key nodes
    if (states.length > 0) {
      const { hash, node } = states[0]; // Use first state as representative
      const gameState = node.game_state;

      if (gameState && gameState.nodes) {
        renderGameNodesOnFloor(floorGroup, gameState, lineNum, hash);
      }
    }

    // Add floor number label (positioned to side of floor)
    const floorLabel = createTextSprite(`Line ${lineNum}`, 100);
    floorLabel.position.set(-180, 0, 0); // To the side, at floor level
    floorGroup.add(floorLabel);

    return floorGroup;
  }

  function createTextSprite(text, size = 50) {
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('2d');
    canvas.width = 256;
    canvas.height = 128;

    context.fillStyle = '#1a1a1a';
    context.fillRect(0, 0, canvas.width, canvas.height);

    context.font = '24px monospace';
    context.fillStyle = '#e0e0e0';
    context.textAlign = 'center';
    context.textBaseline = 'middle';

    const lines = text.split('\n');
    lines.forEach((line, i) => {
      context.fillText(line, canvas.width / 2, (canvas.height / 2) + (i - lines.length / 2 + 0.5) * 30);
    });

    const texture = new THREE.CanvasTexture(canvas);
    const spriteMaterial = new THREE.SpriteMaterial({ map: texture });
    const sprite = new THREE.Sprite(spriteMaterial);
    sprite.scale.set(size, size / 2, 1);

    return sprite;
  }

  function createVerticalEdges(nodesByLine) {
    // Draw edges connecting specific nodes between consecutive floors
    const lineNumbers = Array.from(nodesByLine.keys()).sort((a, b) => a - b);

    // For each consecutive pair of floors
    for (let i = 0; i < lineNumbers.length - 1; i++) {
      const currentLine = lineNumbers[i];
      const nextLine = lineNumbers[i + 1];

      const currentFloorPositions = nodePositionsByFloor.get(currentLine);
      const nextFloorPositions = nodePositionsByFloor.get(nextLine);

      if (!currentFloorPositions || !nextFloorPositions) continue;

      // Match nodes between floors by nodeId
      currentFloorPositions.forEach((fromPos, nodeId) => {
        if (nextFloorPositions.has(nodeId)) {
          const toPos = nextFloorPositions.get(nodeId);

          // Draw edge connecting this specific node across floors
          drawEdgeBetweenNodes(fromPos, toPos, nodeId, currentLine, nextLine);
        }
      });
    }
  }

  function drawEdgeBetweenNodes(fromPos, toPos, nodeId, fromLine, toLine) {
    if (!towerGroup) return;

    const points = [
      new THREE.Vector3(fromPos.x, fromPos.y, fromPos.z),
      new THREE.Vector3(toPos.x, toPos.y, toPos.z)
    ];

    const geometry = new THREE.BufferGeometry().setFromPoints(points);

    // Different colors based on node type
    let color = 0x4a90e2; // default blue
    if (nodeId.includes('character')) {
      color = 0xe2774a; // orange for characters
    } else if (nodeId.includes('item')) {
      color = 0xe2d24a; // yellow for items
    } else if (nodeId.includes('player')) {
      color = 0x4a90e2; // blue for players
    }

    const material = new THREE.LineBasicMaterial({
      color: color,
      transparent: true,
      opacity: 0.4,
      linewidth: 2
    });
    const line = new THREE.Line(geometry, material);
    line.userData = {
      type: 'vertical_edge',
      nodeId,
      fromLine,
      toLine,
      fromPos,
      toPos
    };

    towerGroup.add(line);
  }

  function updateVisualization() {
    buildSkyscraper();

    // Adjust tower position to show current line
    // Position tower so currentLine is centered in view
    towerYOffset = -currentLine * floorHeight;
    if (towerGroup) {
      towerGroup.position.y = towerYOffset;
    }
  }

  function playAnimation() {
    if (isPlaying) {
      isPlaying = false;
      return;
    }

    isPlaying = true;
    currentLine = 0;

    const interval = setInterval(() => {
      if (currentLine >= maxLine || !isPlaying) {
        isPlaying = false;
        clearInterval(interval);
        return;
      }
      currentLine++;
    }, playbackSpeed);
  }

  function resetCamera() {
    if (!controls || !camera) return;
    camera.position.set(400, 300, 400);
    controls.target.set(0, 0, 0);
  }

  function toggleUnexplored() {
    showUnexplored = !showUnexplored;
    loadMetagraph();
  }

  function onMouseMove(event) {
    if (!renderer || !raycaster || !camera) return;

    const rect = renderer.domElement.getBoundingClientRect();
    mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

    raycaster.setFromCamera(mouse, camera);
    const intersects = raycaster.intersectObjects(scene.children, true);

    if (intersects.length > 0) {
      const firstObject = intersects[0].object;

      if (firstObject.userData && firstObject.userData.type) {
        hoveredObject = firstObject;
        tooltipVisible = true;
        tooltipX = event.clientX;
        tooltipY = event.clientY;
        tooltipContent = generateTooltip(firstObject.userData);
      } else {
        tooltipVisible = false;
      }
    } else {
      tooltipVisible = false;
      hoveredObject = null;
    }
  }

  function onMouseClick(event) {
    if (!hoveredObject) return;

    const userData = hoveredObject.userData;

    if (userData.type === 'game_node') {
      console.log('Clicked game node:', userData);
      // Could expand to show full node details
    } else if (userData.type === 'floor') {
      console.log('Clicked floor:', userData.lineNum);
      // Could highlight floor
    }
  }

  function generateTooltip(userData) {
    if (userData.type === 'test_node') {
      return `${userData.label}\nID: ${userData.nodeId}\nFloor: ${userData.floor}`;
    } else if (userData.type === 'game_node') {
      const nodeType = userData.nodeData?.type || 'unknown';
      const cardName = userData.nodeData?.card_name;

      let tooltip = '';

      // Show card name prominently for cards
      if (cardName) {
        tooltip = `${cardName}`;
      } else {
        tooltip = userData.label || nodeType;
      }

      tooltip += `\nLine: ${userData.lineNum}`;

      // Add specific info based on node type
      if (nodeType === 'player') {
        const inkAvail = userData.nodeData.ink_available || 0;
        const lore = userData.nodeData.lore || 0;
        tooltip += `\nInk: ${inkAvail}`;
        tooltip += `\nLore: ${lore}`;
      } else if (nodeType === 'character' || nodeType === 'item') {
        const damage = userData.nodeData.damage || 0;
        const willpower = userData.nodeData.willpower || '?';
        const strength = userData.nodeData.strength || '?';
        tooltip += `\n${strength}/${willpower}`;
        if (damage > 0) tooltip += `\nDamage: ${damage}`;
        if (userData.nodeData.exerted) tooltip += '\n⚠ Exerted';
        if (userData.nodeData.owner) tooltip += `\nOwner: ${userData.nodeData.owner}`;
      } else if (nodeType === 'card_in_zone') {
        if (userData.nodeData.zone) tooltip += `\nZone: ${userData.nodeData.zone}`;
        if (userData.nodeData.owner) tooltip += `\nOwner: ${userData.nodeData.owner}`;
      } else if (nodeType === 'zone') {
        if (userData.nodeData.zone) tooltip += `\nZone: ${userData.nodeData.zone}`;
        if (userData.nodeData.card_count !== undefined) tooltip += `\nCards: ${userData.nodeData.card_count}`;
      }

      return tooltip;
    } else if (userData.type === 'floor') {
      return `Floor Line ${userData.lineNum}\nState: ${userData.stateHash?.substring(0, 8) || 'N/A'}`;
    } else if (userData.type === 'vertical_edge') {
      if (userData.fromFloor && userData.toFloor) {
        return `${userData.nodeId}\n${userData.fromFloor} → ${userData.toFloor}`;
      }
      const nodeName = userData.nodeId.split(':').pop() || userData.nodeId;
      const status = userData.explored ? 'Explored' : 'Unexplored';
      return `${nodeName}\n${status}\nLine ${userData.fromLine} → ${userData.toLine}`;
    } else if (userData.type === 'floor_edge') {
      const edgeType = userData.edge?.type || 'unknown';
      return `${edgeType}\n${userData.edge?.from} → ${userData.edge?.to}`;
    }
    return '';
  }
</script>

<div class="metagraph-tab">
  {#if loading}
    <div class="loading-overlay">
      <div class="spinner"></div>
      <div>Loading metagraph...</div>
    </div>
  {:else if error}
    <div class="error-overlay">
      <strong>Error:</strong> {error}
    </div>
  {/if}

  {#if testMode || metagraph}
    <div class="controls-panel">
      {#if testMode}
        <div class="control-section">
          <h3>Test Mode</h3>
          <div class="stats">
            <div class="stat">
              <span class="stat-label">Floors:</span>
              <span class="stat-value">A, B, C, D, E</span>
            </div>
          </div>
        </div>
      {:else}
        <div class="control-section">
          <h3>Timeline</h3>
          <div class="timeline-controls">
            <button on:click={playAnimation} class="btn-icon">
              {isPlaying ? '⏸' : '▶'}
            </button>
            <input
              type="range"
              min="0"
              max={maxLine}
              bind:value={currentLine}
              class="line-slider"
            />
            <span class="line-label">Line {currentLine} / {maxLine}</span>
          </div>
        </div>

        <div class="control-section">
          <h3>Display</h3>
          <div class="display-controls">
            <label>
              <input type="checkbox" bind:checked={showUnexplored} on:change={toggleUnexplored} />
              Show unexplored
            </label>

            <label>
              Filter by card name:
              <input
                type="text"
                bind:value={cardNameFilter}
                placeholder="e.g., Genie"
                class="card-filter-input"
              />
              {#if cardNameFilter}
                <button on:click={() => cardNameFilter = ''} class="btn-clear">✕</button>
              {/if}
            </label>

            <label>
              Floor Height:
              <input type="range" min="50" max="300" bind:value={floorHeight} on:change={buildSkyscraper} />
              <span>{floorHeight}px</span>
            </label>

            <button on:click={resetCamera} class="btn-secondary">
              Reset Camera
            </button>
          </div>
        </div>

        <div class="control-section">
          <h3>Stats</h3>
          <div class="stats">
            <div class="stat">
              <span class="stat-label">Games:</span>
              <span class="stat-value">{metagraph.metadata.total_games_analyzed}</span>
            </div>
            <div class="stat">
              <span class="stat-label">States:</span>
              <span class="stat-value">{metagraph.metadata.unique_states_deep}</span>
            </div>
            <div class="stat">
              <span class="stat-label">Lines:</span>
              <span class="stat-value">{maxLine}</span>
            </div>
            <div class="stat">
              <span class="stat-label">Transitions:</span>
              <span class="stat-value">{metagraph.metadata.total_transitions}</span>
            </div>
          </div>
        </div>
      {/if}

      <div class="control-section">
        <h3>Controls</h3>
        <div class="help-text">
          <div><strong>WASD</strong> - Move camera around</div>
          <div><strong>Space</strong> - Move camera up</div>
          <div><strong>Mouse Drag</strong> - Rotate view</div>
          <div><strong>↑↓</strong> or <strong>Scroll</strong> - Navigate floors</div>
          <div><strong>Shift</strong> - Move faster</div>
          <div><strong>Hover</strong> - Show tooltips</div>
        </div>
      </div>
    </div>
  {/if}

  <div bind:this={container} class="graph-container"></div>

  {#if tooltipVisible}
    <div
      class="tooltip"
      style="left: {tooltipX + 10}px; top: {tooltipY + 10}px;"
    >
      {tooltipContent}
    </div>
  {/if}
</div>

<style>
  .metagraph-tab {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    position: relative;
    background: #0a0a0a;
    overflow: hidden;
  }

  .graph-container {
    flex: 1;
    width: 100%;
    min-height: 600px;
  }

  .controls-panel {
    background: #1a1a1a;
    border-bottom: 1px solid #333;
    padding: 16px;
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
    z-index: 10;
  }

  .control-section {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .control-section h3 {
    margin: 0;
    font-size: 12px;
    font-weight: 600;
    color: #999;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  .timeline-controls {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .line-slider {
    width: 300px;
    height: 6px;
    border-radius: 3px;
    background: #333;
    outline: none;
    -webkit-appearance: none;
  }

  .line-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #4a90e2;
    cursor: pointer;
  }

  .line-slider::-moz-range-thumb {
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #4a90e2;
    cursor: pointer;
    border: none;
  }

  .line-label {
    font-family: monospace;
    font-size: 13px;
    color: #e0e0e0;
    min-width: 120px;
  }

  .btn-icon {
    background: #2a2a2a;
    border: 1px solid #444;
    color: #e0e0e0;
    padding: 8px 12px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 14px;
    transition: all 0.2s;
  }

  .btn-icon:hover {
    background: #3a3a3a;
    border-color: #4a90e2;
  }

  .btn-secondary {
    background: #2a2a2a;
    border: 1px solid #444;
    color: #e0e0e0;
    padding: 6px 12px;
    border-radius: 4px;
    cursor: pointer;
    font-size: 12px;
    transition: all 0.2s;
  }

  .btn-secondary:hover {
    background: #3a3a3a;
    border-color: #4a90e2;
  }

  .display-controls {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .display-controls label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    color: #e0e0e0;
  }

  .display-controls input[type="checkbox"],
  .display-controls input[type="range"] {
    cursor: pointer;
  }

  .display-controls span {
    font-family: monospace;
    font-size: 11px;
    color: #999;
  }

  .card-filter-input {
    background: #2a2a2a;
    border: 1px solid #444;
    color: #e0e0e0;
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 12px;
    width: 150px;
    font-family: monospace;
  }

  .card-filter-input:focus {
    outline: none;
    border-color: #4a90e2;
  }

  .card-filter-input::placeholder {
    color: #666;
  }

  .btn-clear {
    background: #d32f2f;
    border: none;
    color: white;
    padding: 2px 6px;
    border-radius: 3px;
    cursor: pointer;
    font-size: 11px;
    font-weight: bold;
    transition: all 0.2s;
  }

  .btn-clear:hover {
    background: #f44336;
  }

  .stats {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .stat {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    font-size: 12px;
  }

  .stat-label {
    color: #999;
  }

  .stat-value {
    color: #4a90e2;
    font-family: monospace;
    font-weight: 600;
  }

  .help-text {
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 11px;
    color: #999;
  }

  .help-text strong {
    color: #4a90e2;
    font-family: monospace;
  }

  .loading-overlay,
  .error-overlay {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    background: #1a1a1a;
    padding: 24px 32px;
    border-radius: 8px;
    z-index: 20;
    text-align: center;
  }

  .loading-overlay {
    color: #e0e0e0;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
  }

  .spinner {
    width: 40px;
    height: 40px;
    border: 4px solid #333;
    border-top-color: #4a90e2;
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }

  @keyframes spin {
    to { transform: rotate(360deg); }
  }

  .error-overlay {
    color: #e0e0e0;
    border: 2px solid #d32f2f;
    max-width: 500px;
  }

  .error-overlay strong {
    color: #d32f2f;
  }

  .tooltip {
    position: fixed;
    background: rgba(26, 26, 26, 0.95);
    color: #e0e0e0;
    padding: 8px 12px;
    border-radius: 4px;
    border: 1px solid #4a90e2;
    font-family: monospace;
    font-size: 12px;
    white-space: pre-line;
    pointer-events: none;
    z-index: 1000;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
  }
</style>
