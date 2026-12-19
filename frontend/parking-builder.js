(() => {
  window.modernParkingBuilder = true;
  const $ = (selector) => document.querySelector(selector);
  const NS = "http://www.w3.org/2000/svg";
  const key = "parkly_parking_plan";
  let plan = loadPlan();
  let floorIndex = 0;
  let publicFloor = 0;
  let draft = [];
  let polygonClosed = false;
  let polygonEditActive = false;
  let interaction = null;

  function loadPlan() {
    let stored = {};
    try { stored = JSON.parse(localStorage.getItem(key)) || {}; } catch (_) {}
    if (stored.floors?.length) return stored;
    return {floors:[{name:"Kat 1",points:stored.points||[],slots:stored.slots||[],columns:stored.columns||[],walls:stored.walls||[],ramps:stored.ramps||[],strips:stored.strips||[]}]};
  }

  const current = () => plan.floors[floorIndex];
  function el(name, attrs = {}) {
    const node = document.createElementNS(NS, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  }
  function clearSvg(svg) { svg.querySelectorAll(":scope > :not(.map-grid)").forEach((node) => node.remove()); }
  function svgPoint(svg, event) {
    const p = svg.createSVGPoint();
    p.x = event.clientX; p.y = event.clientY;
    return p.matrixTransform(svg.getScreenCTM().inverse());
  }
  function ensure(floor) {
    floor.slots ||= []; floor.columns ||= []; floor.walls ||= []; floor.ramps ||= []; floor.strips ||= [];
  }
  function saveLocal() {
    localStorage.setItem(key, JSON.stringify(plan));
    setTimeout(() => window.initParkingCreatePreview?.(), 0);
  }
  function openPreview() {
    const overlay=$("#parking-preview");
    if (!overlay) return;
    overlay.hidden=false;
    document.body.style.overflow="hidden";
    requestAnimationFrame(renderPreview);
  }
  function closePreview() {
    const overlay=$("#parking-preview");
    if (!overlay) return;
    overlay.hidden=true;
    document.body.style.overflow="";
  }
  const previewRenderers = new WeakMap();

  function renderPreview() {
    initThreePreview($("#preview-3d-canvas"), plan).catch((error) => {
      console.error(error);
      showToast("3B araç modeli yüklenemedi");
    });
  }

  async function initThreePreview(canvas, parkingPlan) {
    const THREE = await import("three");
    const { GLTFLoader } = await import("three/addons/loaders/GLTFLoader.js");
    const { OrbitControls } = await import("three/addons/controls/OrbitControls.js");

    const previous = previewRenderers.get(canvas);
    const previousCameraState = previous ? {
      position: previous.camera.position.toArray(),
      target: previous.controls.target.toArray(),
      zoom: previous.camera.zoom
    } : null;
    previous?.dispose();
    const isPublicPreview = canvas.id === "parking-public-3d" || canvas.id === "parking-create-3d";
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: isPublicPreview });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    const scene = new THREE.Scene();
    if (isPublicPreview) scene.background = null;
    else scene.background = new THREE.Color(0x0e1723);
    const camera = new THREE.PerspectiveCamera(42, canvas.clientWidth / canvas.clientHeight, 0.1, 160);
    camera.position.set(25, 18, 28);
    const controls = new OrbitControls(camera, canvas);
    controls.target.set(11, Math.max(3, parkingPlan.floors.length * 1.275), 7);
    if (previousCameraState) {
      camera.position.fromArray(previousCameraState.position);
      controls.target.fromArray(previousCameraState.target);
      camera.zoom = previousCameraState.zoom;
      camera.updateProjectionMatrix();
    }
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.update();

    scene.add(new THREE.HemisphereLight(0xddeaff, 0x334055, 1.8));
    const sun = new THREE.DirectionalLight(0xffffff, 2.6);
    sun.position.set(-18, 28, 16);
    sun.castShadow = true;
    scene.add(sun);

    const wx = (value) => value / 900 * 22;
    const wz = (value) => value / 560 * 14;
    const floorHeight = 2.55;
    const loader = new GLTFLoader();
    const arrowTemplate = await loader.loadAsync("/models/arrow.glb");
    const arrowSource = arrowTemplate.scene;
    const arrowBounds = new THREE.Box3().setFromObject(arrowSource);
    const arrowCenter = arrowBounds.getCenter(new THREE.Vector3());

    parkingPlan.floors.forEach((floor, index) => {
      const y = index * floorHeight;
      if (floor.points?.length >= 3) {
        const shape = new THREE.Shape();
        floor.points.forEach((point, pointIndex) => {
          const x = wx(point.x);
          const z = wz(point.y);
          if (pointIndex === 0) shape.moveTo(x, z);
          else shape.lineTo(x, z);
        });
        const geometry = new THREE.ShapeGeometry(shape);
        geometry.rotateX(Math.PI / 2);
        const material = new THREE.MeshPhysicalMaterial({
          color: 0x314c78,
          transparent: true,
          opacity: 0.72,
          roughness: 0.58,
          side: THREE.DoubleSide
        });
        const surface = new THREE.Mesh(geometry, material);
        surface.position.y = y;
        surface.receiveShadow = true;
        scene.add(surface);
      }
      (floor.walls || []).forEach((item) => {
        const wall = new THREE.Mesh(
          new THREE.BoxGeometry(wx(item.width), floorHeight - 0.12, wz(item.height)),
          new THREE.MeshStandardMaterial({ color: 0x29313e, roughness: 0.8 })
        );
        wall.position.set(wx(item.x + item.width / 2), y + (floorHeight - 0.12) / 2, wz(item.y + item.height / 2));
        wall.castShadow = true;
        scene.add(wall);
      });
      (floor.ramps || []).forEach((item) => {
        const arrow = arrowSource.clone(true);
        arrow.updateMatrixWorld(true);
        arrow.position.set(
          wx(item.x + item.width / 2) - arrowCenter.x * arrow.scale.x,
          y + 0.06 - arrowBounds.min.y * arrow.scale.y,
          wz(item.y + item.height / 2) - arrowCenter.z * arrow.scale.z
        );
        const directionRotation = {
          up: Math.PI / 2,
          down: -Math.PI / 2,
          left: Math.PI,
          right: 0
        };
        arrow.rotation.y = (directionRotation[item.direction] ?? 0) + THREE.MathUtils.degToRad(item.rotation || 0);
        arrow.traverse((node) => {
          if (node.isMesh) {
            node.castShadow = true;
            node.receiveShadow = true;
            const paintYellow = (material) => {
              if (!material) return null;
              const replacement = material.clone();
              replacement.color = new THREE.Color(0xffd84d);
              replacement.roughness = 0.42;
              replacement.metalness = 0.08;
              if ("emissive" in replacement) {
                replacement.emissive = new THREE.Color(0x4a3500);
                replacement.emissiveIntensity = 0.06;
              }
              return replacement;
            };
            if (Array.isArray(node.material)) node.material = node.material.map(paintYellow);
            else node.material = paintYellow(node.material);
          }
        });
        scene.add(arrow);
      });
      (floor.strips || []).forEach((item) => {
        const strip = new THREE.Mesh(
          new THREE.BoxGeometry(wx(item.width), 0.018, wz(item.height)),
          new THREE.MeshStandardMaterial({ color: 0xffd84d, emissive: 0x4a3500, roughness: 0.48 })
        );
        strip.position.set(wx(item.x + item.width / 2), y + 0.055, wz(item.y + item.height / 2));
        scene.add(strip);
      });
    });

    (parkingPlan.floors[0]?.columns || []).forEach((firstColumn) => {
      const column = new THREE.Mesh(
        new THREE.BoxGeometry(wx(firstColumn.width), parkingPlan.floors.length * floorHeight + 0.35, wz(firstColumn.height)),
        new THREE.MeshStandardMaterial({ color: 0x7a8493, roughness: 0.72 })
      );
      column.position.set(wx(firstColumn.x + firstColumn.width / 2), (parkingPlan.floors.length * floorHeight + 0.35) / 2, wz(firstColumn.y + firstColumn.height / 2));
      column.castShadow = true;
      scene.add(column);
    });

    const carTemplate = await loader.loadAsync("/models/car.glb");
    const occupiedCarTemplate = await loader.loadAsync("/models/carDolu.glb");
    const occupiedElectricCarTemplate = await loader.loadAsync("/models/carDoluE.glb");
    const chargingTemplate = await loader.loadAsync("/models/car2.glb");
    const carSource = carTemplate.scene;
    const occupiedCarSource = occupiedCarTemplate.scene;
    const occupiedElectricCarSource = occupiedElectricCarTemplate.scene;
    const chargingSource = chargingTemplate.scene;
    const carBounds = new THREE.Box3().setFromObject(carSource);
    const occupiedCarBounds = new THREE.Box3().setFromObject(occupiedCarSource);
    const occupiedElectricCarBounds = new THREE.Box3().setFromObject(occupiedElectricCarSource);
    const chargingBounds = new THREE.Box3().setFromObject(chargingSource);
    const carCenter = carBounds.getCenter(new THREE.Vector3());
    const occupiedCarCenter = occupiedCarBounds.getCenter(new THREE.Vector3());
    const occupiedElectricCarCenter = occupiedElectricCarBounds.getCenter(new THREE.Vector3());
    const chargingCenter = chargingBounds.getCenter(new THREE.Vector3());

    parkingPlan.floors.forEach((floor, floorIndex) => {
      (floor.slots || []).forEach((item) => {
        const chargingSlot = item.type === "charging";
        let occupancy = {};
        try { occupancy = JSON.parse(localStorage.getItem("parkly_slot_occupancy") || "{}"); } catch (_) {}
        const occupied = occupancy[`${floorIndex}:${item.id}`] === "occupied";
        const occupiedElectric = occupied && chargingSlot;
        const source = occupiedElectric ? occupiedElectricCarSource : (occupied ? occupiedCarSource : (chargingSlot ? chargingSource : carSource));
        const bounds = occupiedElectric ? occupiedElectricCarBounds : (occupied ? occupiedCarBounds : (chargingSlot ? chargingBounds : carBounds));
        const center = occupiedElectric ? occupiedElectricCarCenter : (occupied ? occupiedCarCenter : (chargingSlot ? chargingCenter : carCenter));
        const car = source.clone(true);
        car.updateMatrixWorld(true);
        car.position.set(
          wx(item.x + item.width / 2) - center.x * car.scale.x,
          floorIndex * floorHeight + 0.19 - bounds.min.y * car.scale.y,
          wz(item.y + item.height / 2) - center.z * car.scale.z
        );
        car.rotation.y = THREE.MathUtils.degToRad(item.rotation || 0);
        car.traverse((node) => {
          if (node.isMesh) {
            node.castShadow = true;
            node.receiveShadow = true;
            if (occupied) {
              const paintOccupied = (material) => {
                if (!material) return null;
                const replacement = material.clone();
                replacement.color = new THREE.Color(occupiedElectric ? 0x1976d2 : 0xe53935);
                replacement.roughness = 0.42;
                replacement.metalness = 0.08;
                replacement.emissive = new THREE.Color(occupiedElectric ? 0x061b3a : 0x4a0909);
                replacement.emissiveIntensity = 0.12;
                return replacement;
              };
              if (Array.isArray(node.material)) node.material = node.material.map(paintOccupied);
              else node.material = paintOccupied(node.material);
              return;
            }
            const paintMaterial = (material) => {
              if (!material) return null;
              const replacement = material.clone();
              replacement.color = new THREE.Color(chargingSlot ? 0x35d07f : 0xffd84d);
              replacement.roughness = 0.38;
              replacement.metalness = 0.12;
              replacement.emissive = new THREE.Color(chargingSlot ? 0x08351f : 0x241900);
              replacement.emissiveIntensity = 0.08;
              return replacement;
            };
            if (Array.isArray(node.material)) node.material = node.material.map(paintMaterial);
            else node.material = paintMaterial(node.material);
          }
        });
        scene.add(car);
      });
    });

    let frame = 0;
    const animate = () => {
      frame = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    const resize = () => {
      if (!canvas.clientWidth || !canvas.clientHeight) return;
      renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
      camera.aspect = canvas.clientWidth / canvas.clientHeight;
      camera.updateProjectionMatrix();
    };
    const resizeObserver = new ResizeObserver(resize);
    resizeObserver.observe(canvas);
    animate();

    const handle = {
      camera,
      controls,
      dispose() {
        cancelAnimationFrame(frame);
        resizeObserver.disconnect();
        controls.dispose();
        renderer.dispose();
        scene.traverse((node) => {
          if (node.geometry) node.geometry.dispose();
          if (node.material) {
            if (Array.isArray(node.material)) node.material.forEach((material) => material.dispose());
            else node.material.dispose();
          }
        });
      }
    };
    previewRenderers.set(canvas, handle);
    return handle;
  }

  function initWebGLPreview(canvas, parkingPlan) {
    if (!canvas) return null;
    const gl=canvas.getContext("webgl",{antialias:true,alpha:false});
    if (!gl) return null;
    const vs=`
      attribute vec3 aPosition;
      attribute vec3 aNormal;
      attribute vec3 aColor;
      uniform mat4 uViewProjection;
      varying vec3 vNormal;
      varying vec3 vColor;
      void main(){
        gl_Position=uViewProjection*vec4(aPosition,1.0);
        vNormal=aNormal;
        vColor=aColor;
      }`;
    const fs=`
      precision mediump float;
      varying vec3 vNormal;
      varying vec3 vColor;
      uniform float uOpacity;
      void main(){
        vec3 light=normalize(vec3(-0.45,0.85,-0.35));
        float diffuse=max(dot(normalize(vNormal),light),0.0);
        float ambient=0.34;
        gl_FragColor=vec4(vColor*(ambient+diffuse*0.66),uOpacity);
      }`;
    function shader(type,source){
      const item=gl.createShader(type);gl.shaderSource(item,source);gl.compileShader(item);
      if(!gl.getShaderParameter(item,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(item));
      return item;
    }
    const program=gl.createProgram();
    gl.attachShader(program,shader(gl.VERTEX_SHADER,vs));
    gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fs));
    gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);

    const vertices=[];
    function vertex(p,n,c){vertices.push(p[0],p[1],p[2],n[0],n[1],n[2],c[0],c[1],c[2]);}
    function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
    function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
    function orientTriangle(a,b,c,n){
      const ab=[b[0]-a[0],b[1]-a[1],b[2]-a[2]];
      const ac=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];
      const computed=cross(ab,ac);
      if(dot(computed,n)<0) return [a,c,b,n];
      return [a,b,c,n];
    }
    function tri(a,b,c,n,color){
      const oriented=orientTriangle(a,b,c,n);
      vertex(oriented[0],oriented[3],color);
      vertex(oriented[1],oriented[3],color);
      vertex(oriented[2],oriented[3],color);
    }
    function quad(a,b,c,d,n,color){
      tri(a,b,c,n,color);tri(a,c,d,n,color);
    }
    function box(x1,y1,z1,x2,y2,z2,color){
      const p=[[x1,y1,z1],[x2,y1,z1],[x2,y2,z1],[x1,y2,z1],[x1,y1,z2],[x2,y1,z2],[x2,y2,z2],[x1,y2,z2]];
      const faces=[
        [[0,3,2,1],[0,0,-1]],[[4,5,6,7],[0,0,1]],[[0,1,5,4],[0,-1,0]],
        [[3,7,6,2],[0,1,0]],[[0,4,7,3],[-1,0,0]],[[1,2,6,5],[1,0,0]]
      ];
      faces.forEach(([idx,n])=>quad(p[idx[0]],p[idx[1]],p[idx[2]],p[idx[3]],n,color));
    }
    function prism(points,bottom,top,color){
      for(let i=1;i<points.length-1;i++){
        tri([points[0][0],top,points[0][1]],[points[i][0],top,points[i][1]],[points[i+1][0],top,points[i+1][1]],[0,1,0],color);
      }
      for(let i=0;i<points.length;i++){
        const a=points[i],b=points[(i+1)%points.length];
        const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz)||1;
        const n=[dz/length,0,-dx/length];
        quad([a[0],bottom,a[1]],[b[0],bottom,b[1]],[b[0],top,b[1]],[a[0],top,a[1]],n,color);
      }
    }
    const wx=(value)=>value/900*22, wz=(value)=>value/560*14;
    const floorHeight=2.55;
    parkingPlan.floors.forEach((floor,index)=>{
      const y=index*floorHeight;
      if(floor.points?.length>=3) prism(floor.points.map(p=>[wx(p.x),wz(p.y)]),y-0.12,y+0.02,[0.18,0.29,0.48]);
      (floor.walls||[]).forEach(item=>{
        box(wx(item.x),y,wz(item.y),wx(item.x+item.width),y+floorHeight-0.12,wz(item.y+item.height),[0.16,0.19,0.24]);
      });
      (floor.slots||[]).forEach(item=>{
        const color=item.type==="charging"?[0.18,0.78,0.43]:[0.68,0.74,0.82];
        box(wx(item.x),y+0.08,wz(item.y),wx(item.x+item.width),y+0.22,wz(item.y+item.height),color);
      });
      (floor.ramps||[]).forEach(item=>{
        const cx=wx(item.x+item.width/2);
        const cz=wz(item.y+item.height/2);
        const horizontal=item.direction==="left"||item.direction==="right";
        const halfX=wx(horizontal?item.width/2:item.height/2);
        const halfZ=wz(horizontal?item.height/2:item.width/2);
        box(cx-halfX,y+0.05,cz-halfZ,cx+halfX,y+0.25,cz+halfZ,[0.95,0.63,0.12]);
      });
      (floor.strips||[]).forEach(item=>{
        const cx=wx(item.x+item.width/2);
        const cz=wz(item.y+item.height/2);
        const halfX=wx(item.width/2);
        const halfZ=wz(item.height/2);
        box(cx-halfX,y+0.025,cz-halfZ,cx+halfX,y+0.045,cz+halfZ,[0.95,0.76,0.12]);
      });
    });
    const uniqueColumns=[];
    (parkingPlan.floors[0]?.columns||[]).forEach(item=>{
      const key=`${item.x}:${item.y}:${item.width}:${item.height}`;
      if(!uniqueColumns.some(c=>c.key===key)) uniqueColumns.push({key,item});
    });
    const top=parkingPlan.floors.length*floorHeight+0.35;
    uniqueColumns.forEach(({item})=>{
      box(wx(item.x),0,wz(item.y),wx(item.x+item.width),top,wz(item.y+item.height),[0.48,0.52,0.58]);
    });

    const buffer=gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);
    const stride=9*4;
    const position=gl.getAttribLocation(program,"aPosition");
    const normal=gl.getAttribLocation(program,"aNormal");
    const color=gl.getAttribLocation(program,"aColor");
    gl.enableVertexAttribArray(position);gl.vertexAttribPointer(position,3,gl.FLOAT,false,stride,0);
    gl.enableVertexAttribArray(normal);gl.vertexAttribPointer(normal,3,gl.FLOAT,false,stride,3*4);
    gl.enableVertexAttribArray(color);gl.vertexAttribPointer(color,3,gl.FLOAT,false,stride,6*4);
    const vp=gl.getUniformLocation(program,"uViewProjection");
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(true);
    const opacityLocation=gl.getUniformLocation(program,"uOpacity");
    gl.uniform1f(opacityLocation,0.82);

    let yaw=-0.78,pitch=0.58,radius=31;
    const target=[11,Math.max(3,parkingPlan.floors.length*floorHeight*.55),7];
    function norm(v){const l=Math.hypot(v[0],v[1],v[2])||1;return [v[0]/l,v[1]/l,v[2]/l];}
    function cross(a,b){return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];}
    function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
    function lookAt(eye,center,up){
      const z=norm([eye[0]-center[0],eye[1]-center[1],eye[2]-center[2]]);
      const x=norm(cross(up,z));const y=cross(z,x);
      return [x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1];
    }
    function perspective(fovy,aspect,near,far){
      const f=1/Math.tan(fovy/2),nf=1/(near-far);
      return [f/aspect,0,0,0,0,f,0,0,0,0,(far+near)*nf,-1,0,0,(2*far*near)*nf,0];
    }
    function multiply(a,b){
      const out=new Array(16).fill(0);
      for(let c=0;c<4;c++)for(let r=0;r<4;r++)for(let k=0;k<4;k++)out[c*4+r]+=a[k*4+r]*b[c*4+k];
      return out;
    }
    function draw(){
      const dpr=Math.min(window.devicePixelRatio||1,2);
      const width=Math.max(1,canvas.clientWidth),height=Math.max(1,canvas.clientHeight);
      if(canvas.width!==Math.floor(width*dpr)||canvas.height!==Math.floor(height*dpr)){canvas.width=Math.floor(width*dpr);canvas.height=Math.floor(height*dpr);}
      gl.viewport(0,0,canvas.width,canvas.height);
      gl.clearColor(0.055,0.075,0.105,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      const cp=Math.cos(pitch),eye=[target[0]+radius*Math.sin(yaw)*cp,target[1]+radius*Math.sin(pitch),target[2]+radius*Math.cos(yaw)*cp];
      const view=lookAt(eye,target,[0,1,0]);
      const projection=perspective(Math.PI/4,canvas.width/canvas.height,0.1,160);
      gl.uniformMatrix4fv(vp,false,new Float32Array(multiply(projection,view)));
      gl.drawArrays(gl.TRIANGLES,0,vertices.length/9);
    }
    let dragging=false,lastX=0,lastY=0,button=0;
    canvas.onpointerdown=(event)=>{dragging=true;lastX=event.clientX;lastY=event.clientY;button=event.button;canvas.setPointerCapture?.(event.pointerId);};
    canvas.onpointermove=(event)=>{
      if(!dragging)return;
      const dx=event.clientX-lastX,dy=event.clientY-lastY;lastX=event.clientX;lastY=event.clientY;
      if(button===2){target[0]-=dx*.035;target[2]+=dy*.035;}else{yaw-=dx*.008;pitch=Math.max(-0.05,Math.min(1.35,pitch+dy*.006));}
      draw();
    };
    canvas.onpointerup=()=>{dragging=false;};
    canvas.oncontextmenu=(event)=>event.preventEvent?.()||event.preventDefault();
    canvas.onwheel=(event)=>{event.preventDefault();radius=Math.max(12,Math.min(55,radius+event.deltaY*.025));draw();};
    draw();
    return {draw};
  }
  function copyBoundary(floor) {
    if (!floor.points?.length && plan.floors[0]?.points?.length) {
      floor.points = plan.floors[0].points.map((p) => ({x:p.x,y:p.y}));
    }
  }

  function findItem(id) {
    for (const floor of plan.floors) {
      for (const collection of [floor.slots||[],floor.columns||[],floor.walls||[],floor.ramps||[],floor.strips||[]]) {
        const found = collection.find((item) => item.id === id);
        if (found) return found;
      }
    }
  }

  function deleteItem(id) {
    for (const floor of plan.floors) {
      for (const key of ["slots","columns","walls","ramps","strips"]) {
        const collection=floor[key]||[];
        const index=collection.findIndex((item)=>item.id===id);
        if (index>=0) {
          collection.splice(index,1);
          saveLocal();
          renderEditor();
          renderPublic();
          return true;
        }
      }
    }
    return false;
  }

  function transform(item) {
    const cx=item.x+(item.width||0)/2, cy=item.y+(item.height||0)/2;
    return `translate(${cx} ${cy}) rotate(${item.rotation||0}) translate(${-cx} ${-cy})`;
  }

  function addWallHandles(group,item,kind="wall") {
    const handleClass=kind==="column"?"object-handle resize-proximity":"object-handle";
    const edgeClass=kind==="column"?"edge-handle resize-proximity":"edge-handle";
    const corners=[[item.x,item.y,"nw"],[item.x+item.width,item.y,"ne"],[item.x,item.y+item.height,"sw"],[item.x+item.width,item.y+item.height,"se"]];
    corners.forEach(([x,y,name])=>group.appendChild(el("circle",{cx:x,cy:y,r:6,class:handleClass,"data-wall-resize":name})));
    [[item.x+item.width/2,item.y,"n"],[item.x+item.width,item.y+item.height/2,"e"],[item.x+item.width/2,item.y+item.height,"s"],[item.x,item.y+item.height/2,"w"]].forEach(([x,y,name])=>group.appendChild(el("rect",{x:x-5,y:y-5,width:10,height:10,rx:2,class:edgeClass,"data-wall-resize":name})));
  }

  function renderRect(svg,item,kind,editable=false) {
    const group=el("g",{"data-object-id":item.id,"data-object-kind":kind,class:"editor-object",transform:transform(item)});
    let shapeClass=kind==="wall"?"wall-object":kind==="strip"?"direction-strip":kind==="column"?"column-object":kind==="charging"?"parking-slot charging-slot":"parking-slot";
    if (kind==="slot"||kind==="charging") {
      const cx=item.x+item.width/2;
      const cy=item.y+item.height/2;
      const imageGroup=el("g",{transform:`rotate(90 ${cx} ${cy})`});
      imageGroup.appendChild(el("image",{
        href:"/image/cartopdown.png",
        x:cx-item.height/2,
        y:cy-item.width/2,
        width:item.height,
        height:item.width,
        preserveAspectRatio:"xMidYMid meet",
        class:"vehicle-topdown"
      }));
      group.appendChild(imageGroup);
      if (kind==="charging") {
        group.appendChild(el("rect",{x:item.x,y:item.y,width:item.width,height:item.height,rx:5,fill:"none",stroke:"#22b573","stroke-width":"3"}));
      }
    } else {
      const shape=el("rect",{x:item.x,y:item.y,width:item.width,height:item.height,rx:kind==="wall"?2:5,class:shapeClass});
      group.appendChild(shape);
    }
    if (kind==="ramp") {
      const text=el("text",{x:item.x+item.width/2,y:item.y+item.height/2+5,class:"ramp-label","text-anchor":"middle"});
      text.textContent=item.direction==="up"?"↑":item.direction==="down"?"↓":item.direction==="left"?"←":"→";
      group.appendChild(text);
    }
    if (kind==="strip") {
      const text=el("text",{x:item.x+item.width/2,y:item.y+item.height/2+5,class:"strip-label","text-anchor":"middle"});
      text.textContent=item.direction==="left"?"← SOL":item.direction==="right"?"SAĞ →":"↑ İLERİ";
      group.appendChild(text);
    }
    if (editable && (kind==="wall"||kind==="strip"||kind==="column")) addWallHandles(group,item,kind);
    svg.appendChild(group);
  }

  function renderRampAnimation(svg,ramp) {
    const group=el("g",{"data-object-id":ramp.id,"data-object-kind":"ramp",class:"editor-object",transform:transform(ramp)});
    group.appendChild(el("rect",{x:ramp.x,y:ramp.y,width:ramp.width,height:ramp.height,rx:6,class:"ramp-object"}));
    const sign=el("rect",{x:ramp.x+7,y:ramp.y+7,width:ramp.width-14,height:ramp.height-14,rx:5,class:"ramp-direction-sign"});
    group.appendChild(sign);
    const cx=ramp.x+ramp.width/2,cy=ramp.y+ramp.height/2;
    const horizontal=ramp.direction==="left"||ramp.direction==="right";
    const p=horizontal?
      (ramp.direction==="left"?`${cx-14},${cy-16} ${cx+15},${cy} ${cx-14},${cy+16}`:`${cx-15},${cy} ${cx+14},${cy-16} ${cx+14},${cy+16}`):
      (ramp.direction==="up"?`${cx},${cy-18} ${cx+16},${cy+14} ${cx-16},${cy+14}`:`${cx-16},${cy-14} ${cx+16},${cy-14} ${cx},${cy+18}`);
    const tri=el("polygon",{points:p,class:"ramp-arrow"});
    const travel=horizontal?(ramp.direction==="left"?-12:12):(ramp.direction==="up"?-12:12);
    const dx=horizontal?travel:0,dy=horizontal?0:travel;
    tri.appendChild(el("animateTransform",{attributeName:"transform",type:"translate",values:`${dx*-0.55} ${dy*-0.55};${dx} ${dy};${dx*-0.55} ${dy*-0.55}`,keyTimes:"0;0.5;1",dur:"0.72s",repeatCount:"indefinite",calcMode:"spline",keySplines:".42 0 .58 1;.42 0 .58 1"}));
    group.appendChild(tri);
    svg.appendChild(group);
  }

  function renderEditor() {
    const svg=$("#parking-editor");
    if (!svg) return;
    clearSvg(svg);
    const floor=current(); ensure(floor);
    if (floor.points?.length>=3) {
      svg.appendChild(el("polygon",{points:floor.points.map((p)=>`${p.x},${p.y}`).join(" "),class:`parking-polygon${floorIndex>0?" boundary-preview":""}`,"data-polygon-boundary":"true"}));
    }
    if (floorIndex===0 && floor.points?.length>=3 && polygonEditActive) {
      floor.points.forEach((point,index)=>{
        svg.appendChild(el("circle",{cx:point.x,cy:point.y,r:8,class:"polygon-point-handle","data-polygon-point":index}));
      });
    }
    floor.walls.forEach((item)=>renderRect(svg,item,"wall",true));
    floor.strips.forEach((item)=>renderRect(svg,item,"strip",true));
    if (floorIndex===0) {
      floor.columns.forEach((item)=>renderRect(svg,item,"column",true));
    } else {
      (plan.floors[0]?.columns||[]).forEach((item)=>{
        svg.appendChild(el("rect",{
          x:item.x,
          y:item.y,
          width:item.width,
          height:item.height,
          rx:3,
          class:"column-projection",
          "pointer-events":"none"
        }));
      });
    }
    floor.slots.forEach((item)=>renderRect(svg,item,item.type==="charging"?"charging":"slot",true));
    floor.ramps.forEach((item)=>renderRampAnimation(svg,item));
    if (floorIndex===0 && !polygonClosed && draft.length) {
      svg.appendChild(el("polyline",{points:draft.map((p)=>`${p.x},${p.y}`).join(" "),fill:"none",stroke:"#4f7cff","stroke-width":"3","stroke-dasharray":"7 5"}));
      draft.forEach((p)=>svg.appendChild(el("circle",{cx:p.x,cy:p.y,r:6,class:"polygon-point"})));
    }
    $("#floor-label").textContent=floor.name;
    $("#polygon-mode").disabled=floorIndex!==0;
    $("#polygon-mode").title=floorIndex===0?"Çokgen çiz":"Çokgen yalnızca Kat 1 için çizilir";
    const columnPalette=document.querySelector('[data-object-type="column"]');
    if (columnPalette) {
      columnPalette.draggable=floorIndex===0;
      columnPalette.classList.toggle("disabled-palette",floorIndex!==0);
      columnPalette.title=floorIndex===0?"Kat 1'e kolon sürükleyin":"Kolonlar yalnızca Kat 1'e eklenebilir";
    }
  }

  function renderPublic() {
    const tabs=$("#public-floor-tabs"); if (!tabs) return;
    tabs.innerHTML="";
    plan.floors.forEach((floor,i)=>{
      const button=document.createElement("button");
      button.textContent=floor.name; button.className=i===publicFloor?"active":"";
      button.onclick=()=>{publicFloor=i;renderPublic();}; tabs.appendChild(button);
    });
    const svg=$("#public-map"),floor=plan.floors[publicFloor];
    if (!floor?.points?.length) { $("#public-map-empty").hidden=false;svg.hidden=true;return; }
    $("#public-map-empty").hidden=true;svg.hidden=false;clearSvg(svg);
    svg.appendChild(el("polygon",{points:floor.points.map((p)=>`${p.x},${p.y}`).join(" "),class:"parking-polygon"}));
    floor.walls.forEach((item)=>renderRect(svg,item,"wall"));
    floor.strips.forEach((item)=>renderRect(svg,item,"strip"));
    if (publicFloor===0) floor.columns.forEach((item)=>renderRect(svg,item,"column"));
    floor.slots.forEach((item)=>renderRect(svg,item,item.type==="charging"?"charging":"slot"));
    floor.ramps.forEach((item)=>renderRampAnimation(svg,item));
  }

  function addObject(type,p) {
    const floor=current();ensure(floor);
    if (type==="column" && floorIndex!==0) {
      showToast("Kolonlar yalnızca Kat 1'e eklenebilir");
      return;
    }
    if (type==="slot"||type==="charging") floor.slots.push({id:`slot-${Date.now()}`,x:p.x-29,y:p.y-16,width:58,height:32,type,label:String(floor.slots.length+1).padStart(2,"0"),rotation:0});
    if (type==="column") floor.columns.push({id:`column-${Date.now()}`,x:p.x-18,y:p.y-18,width:36,height:36,rotation:0});
    if (type==="wall") floor.walls.push({id:`wall-${Date.now()}`,x:p.x-55,y:p.y-5,width:110,height:10,rotation:0});
    if (type==="ramp") floor.ramps.push({id:`ramp-${Date.now()}`,x:p.x-60,y:p.y-24,width:120,height:48,direction:$("#ramp-direction").value,rotation:0});
    if (type==="strip") {
      const direction=$("#strip-direction").value;
      const width=direction==="forward"?16:110;
      const height=direction==="forward"?110:16;
      floor.strips.push({id:`strip-${Date.now()}`,x:p.x-width/2,y:p.y-height/2,width,height,direction,rotation:0});
    }
    renderEditor();
  }

  function onEditorPointerDown(event) {
    const svg=$("#parking-editor"); if (event.target.closest("#parking-editor")!==svg) return;
    event.preventEvent?.();
    event.preventDefault();
    event.stopPropagation();
    const p=svgPoint(svg,event);
    const resizeHandle=event.target.closest("[data-wall-resize]");
    const group=event.target.closest("[data-object-id]");
    const polygonPoint=event.target.closest("[data-polygon-point]");
    if (polygonPoint) {
      interaction={kind:"polygon-point",index:Number(polygonPoint.dataset.polygonPoint)};
      svg.setPointerCapture?.(event.pointerId);
      return;
    }
    if (resizeHandle&&group) {
      const item=findItem(group.dataset.objectId);
      interaction={kind:"wall-resize",item,handle:resizeHandle.dataset.wallResize,original:{x:item.x,y:item.y,width:item.width,height:item.height}};
      svg.setPointerCapture?.(event.pointerId); return;
    }
    if (group) {
      const item=findItem(group.dataset.objectId);
      interaction={kind:"move",item,offsetX:p.x-(item.x+item.width/2),offsetY:p.y-(item.y+item.height/2)};
      svg.setPointerCapture?.(event.pointerId); return;
    }
    if (floorIndex!==0||polygonClosed||!polygonEditActive||svg.dataset.polygonEditActive !== "true") return;
    if (draft.length>=3&&Math.hypot(p.x-draft[0].x,p.y-draft[0].y)<18) {
      current().points=draft.map((point)=>({x:point.x,y:point.y}));
      draft=[];polygonClosed=true;polygonEditActive=false;
      $("#parking-editor").dataset.polygonEditActive="false";
      $("#edit-polygon")?.classList.remove("active");
      if ($("#edit-polygon")) $("#edit-polygon").textContent="Edit Çokgen";
      renderEditor();showToast("Kat 1 sınırı oluşturuldu");return;
    }
    draft.push({x:Math.round(p.x),y:Math.round(p.y)});renderEditor();
  }

  function updateColumnHandles(p) {
    const svg=$("#parking-editor");
    if (!svg) return;
    const threshold=8;
    svg.querySelectorAll('[data-object-kind="column"]').forEach((group)=>{
      const item=findItem(group.dataset.objectId);
      if (!item) return;
      const dx=Math.max(item.x-p.x,0,p.x-(item.x+item.width));
      const dy=Math.max(item.y-p.y,0,p.y-(item.y+item.height));
      const distance=Math.sqrt(dx*dx+dy*dy);
      group.querySelectorAll(".resize-proximity").forEach((handle)=>{
        const visible=distance<=threshold;
        handle.classList.toggle("visible",visible);
        handle.style.opacity=visible?"1":"0";
        handle.style.pointerEvents=visible?"all":"none";
      });
    });
  }

  function hideColumnHandles() {
    $("#parking-editor")?.querySelectorAll(".resize-proximity").forEach((handle)=>{
      handle.classList.remove("visible");
      handle.style.opacity="0";
      handle.style.pointerEvents="none";
    });
  }

  function onPointerMove(event) {
    const p=svgPoint($("#parking-editor"),event);
    updateColumnHandles(p);
    if (!interaction) return;
    if (interaction.kind==="polygon-point") {
      current().points[interaction.index]={x:Math.round(p.x),y:Math.round(p.y)};
      renderEditor();
      return;
    }
    const item=interaction.item;
    if (interaction.kind==="move") {
      item.x=Math.round(p.x-interaction.offsetX-item.width/2);
      item.y=Math.round(p.y-interaction.offsetY-item.height/2);
    } else {
      const o=interaction.original,h=interaction.handle;
      if (h.includes("w")) {item.x=Math.min(p.x,o.x+o.width-20);item.width=o.x+o.width-item.x;}
      if (h.includes("e")) item.width=Math.max(20,p.x-o.x);
      if (h.includes("n")) {item.y=Math.min(p.y,o.y+o.height-6);item.height=o.y+o.height-item.y;}
      if (h.includes("s")) item.height=Math.max(6,p.y-o.y);
    }
    renderEditor();
  }
  function onPointerUp() { if (interaction){interaction=null;saveLocal();renderEditor();} hideColumnHandles(); }
  function onWheel(event) {
    const group=event.target.closest?.("[data-object-id]");
    if (!group) return;
    event.preventDefault();
    const item=findItem(group.dataset.objectId);
    if (!item) return;
    item.rotation=((item.rotation||0)+(event.deltaY<0?15:-15)+360)%360;
    renderEditor();
  }

  function switchFloor(index) {
    floorIndex=Math.max(0,Math.min(plan.floors.length-1,index));
    const floor=current();ensure(floor);
    if (floorIndex>0&&!floor.points?.length&&plan.floors[0]?.points?.length) floor.points=plan.floors[0].points.map((p)=>({x:p.x,y:p.y}));
    polygonClosed=floor.points?.length>=3;polygonEditActive=false;draft=[];
    $("#parking-editor").dataset.polygonEditActive="false";
    $("#edit-polygon")?.classList.remove("active");
    renderEditor();
  }

  $("#parking-editor")?.addEventListener("pointerdown",onEditorPointerDown,true);
  $("#parking-editor")?.addEventListener("pointermove",onPointerMove);
  $("#parking-editor")?.addEventListener("pointerup",onPointerUp);
  $("#parking-editor")?.addEventListener("pointerleave",()=>{
    hideColumnHandles();
  });
  $("#parking-editor")?.addEventListener("wheel",onWheel,{passive:false});
  let contextTarget=null;
  $("#parking-editor")?.addEventListener("contextmenu",(event)=>{
    const target=event.target.closest("[data-object-id], [data-polygon-point], [data-polygon-boundary]");
    if (!target) return;
    event.preventDefault();
    contextTarget=target;
    const menu=$("#map-context-menu");
    menu.hidden=false;
    menu.style.left=`${Math.min(event.clientX,window.innerWidth-160)}px`;
    menu.style.top=`${Math.min(event.clientY,window.innerHeight-50)}px`;
  });
  $("#delete-map-item")?.addEventListener("click",()=>{
    if (!contextTarget) return;
    const objectTarget=contextTarget.closest("[data-object-id]");
    if (objectTarget) deleteItem(objectTarget.dataset.objectId);
    const pointTarget=contextTarget.closest("[data-polygon-point]");
    if (pointTarget) {
      current().points.splice(Number(pointTarget.dataset.polygonPoint),1);
      if (current().points.length<3) {
        current().points=[];
        polygonClosed=false;
      }
      saveLocal();
      renderEditor();
    }
    if (contextTarget.matches?.("[data-polygon-boundary]")) {
      current().points=[];
      polygonClosed=false;
      polygonEditActive=false;
      saveLocal();
      renderEditor();
    }
    $("#map-context-menu").hidden=true;
    contextTarget=null;
  });
  document.addEventListener("click",(event)=>{
    if (!event.target.closest("#map-context-menu")) $("#map-context-menu").hidden=true;
  });
  window.addEventListener("blur",()=>{$("#map-context-menu").hidden=true;});
  $("#object-palette")?.querySelectorAll("[draggable]").forEach((item)=>{
    item.addEventListener("dragstart",(event)=>event.dataTransfer.setData("text/plain",item.dataset.objectType));
  });
  $("#parking-editor")?.addEventListener("dragover",(event)=>event.preventDefault());
  $("#parking-editor")?.addEventListener("drop",(event)=>{event.preventDefault();const type=event.dataTransfer.getData("text/plain");if(type)addObject(type,svgPoint($("#parking-editor"),event));});

  function beginPolygonEdit() {
    if (floorIndex!==0) {
      polygonEditActive=false;
      draft=[];
      $("#parking-editor").dataset.polygonEditActive="false";
      $("#edit-polygon")?.classList.remove("active");
      $("#edit-polygon")?.setAttribute("aria-pressed","false");
      $("#polygon-edit-help").textContent="Çokgen yalnız Kat 1'de düzenlenebilir.";
      if ($("#edit-polygon")) $("#edit-polygon").textContent="Edit Çokgen";
      showToast("Çokgen yalnızca Kat 1 için düzenlenebilir");
      return;
    }
    if (polygonEditActive) {
      polygonEditActive=false;
      draft=[];
      $("#parking-editor").dataset.polygonEditActive="false";
      $("#edit-polygon")?.classList.remove("active");
      $("#edit-polygon")?.setAttribute("aria-pressed","false");
      $("#polygon-edit-help").textContent="Çokgeni düzenlemek için önce bu düğmeye basın.";
      if ($("#edit-polygon")) $("#edit-polygon").textContent="Edit Çokgen";
      saveLocal();
      fetch("/api/parking-plan",{method:"PUT",headers:{ "Content-Type":"application/json"},body:JSON.stringify(plan)}).catch(()=>{});
      renderEditor();
      showToast("Çokgen değişiklikleri onaylandı");
      return;
    }
    polygonEditActive=true;
    draft=[];
    $("#parking-editor").dataset.polygonEditActive="true";
    if (current().points?.length>=3) {
      polygonClosed=true;
    } else {
      polygonClosed=false;
      current().points=[];
    }
    $("#edit-polygon")?.classList.add("active");
    $("#edit-polygon")?.setAttribute("aria-pressed","true");
    $("#polygon-edit-help").textContent="Noktaları sürükleyin. Onaylamak için butona tekrar basın.";
    if ($("#edit-polygon")) $("#edit-polygon").textContent="Değişiklikleri Onayla";
    renderEditor();
  }
  $("#polygon-mode")?.addEventListener("click",beginPolygonEdit);
  $("#edit-polygon")?.addEventListener("click",beginPolygonEdit);
  $("#floor-prev")?.addEventListener("click",()=>switchFloor(floorIndex-1));
  $("#floor-next")?.addEventListener("click",()=>switchFloor(floorIndex+1));
  $("#add-floor")?.addEventListener("click",()=>{
    const floor={name:`Kat ${plan.floors.length+1}`,points:[],slots:[],columns:[],walls:[],ramps:[]};
    copyBoundary(floor);ensure(floor);plan.floors.push(floor);floorIndex=plan.floors.length-1;polygonClosed=floor.points.length>=3;polygonEditActive=false;draft=[];
    $("#parking-editor").dataset.polygonEditActive="false";
    $("#edit-polygon")?.classList.remove("active");
    renderEditor();
  });
  $("#undo-point")?.addEventListener("click",()=>{draft.pop();renderEditor();});
  $("#clear-plan")?.addEventListener("click",()=>{plan={floors:[{name:"Kat 1",points:[],slots:[],columns:[],walls:[],ramps:[],strips:[]}]};floorIndex=0;draft=[];polygonClosed=false;polygonEditActive=false;$("#parking-editor").dataset.polygonEditActive="false";$("#edit-polygon")?.classList.remove("active");saveLocal();renderEditor();renderPublic();});
  $("#save-plan")?.addEventListener("click",()=>{
    if(!plan.floors[0]?.points?.length){showToast("Önce Kat 1 sınırını oluşturun");return;}
    saveLocal();fetch("/api/parking-plan",{method:"PUT",headers:{ "Content-Type":"application/json"},body:JSON.stringify(plan)}).catch(()=>{});renderPublic();showToast("Otopark planı kaydedildi");
  });
  $("#open-preview")?.addEventListener("click",openPreview);
  $("#close-preview")?.addEventListener("click",closePreview);
  $("#close-preview-footer")?.addEventListener("click",closePreview);
  $("#parking-preview")?.addEventListener("click",(event)=>{if(event.target===event.currentTarget) closePreview();});
  document.addEventListener("keydown",(event)=>{
    if (event.key==="Escape") {
      if (!$("#parking-preview")?.hidden) closePreview();
      else if (polygonEditActive) beginPolygonEdit();
    }
  });

  polygonClosed=current().points?.length>=3;
  ensure(current());renderEditor();renderPublic();

  window.addEventListener("parking-plan-loaded",(event)=>{
    if(!event.detail) return;
    plan=event.detail.floors?.length?event.detail:{floors:[{name:"Kat 1",points:event.detail.points||[],slots:event.detail.slots||[],columns:event.detail.columns||[],walls:event.detail.walls||[],ramps:event.detail.ramps||[],strips:event.detail.strips||[]}]};
    floorIndex=0;polygonClosed=current().points?.length>=3;draft=[];ensure(current());renderEditor();renderPublic();
  });

  function initPublicPreview() {
    const canvas=$("#parking-public-3d");
    const parkingView=$("#view-parking");
    if (!canvas || !parkingView?.classList.contains("active")) return;
    initThreePreview(canvas, plan).catch((error) => console.error(error));
  }

  function initCreatePreview() {
    const canvas=$("#parking-create-3d");
    const createView=$("#view-parking-create");
    if (!canvas || !createView?.classList.contains("active")) return;
    initThreePreview(canvas, plan).catch((error) => console.error(error));
  }

  window.initParkingPublicPreview=initPublicPreview;
  window.initParkingCreatePreview=initCreatePreview;
  document.addEventListener("click",(event)=>{
    if (event.target.closest("[data-view='parking']")) setTimeout(initPublicPreview,150);
    if (event.target.closest("[data-view='parking-create']")) setTimeout(initCreatePreview,150);
  });
  window.addEventListener("parking-plan-loaded",()=>setTimeout(initPublicPreview,150));
  window.addEventListener("parking-occupancy-changed",()=>setTimeout(initPublicPreview,50));
  setTimeout(()=>{initPublicPreview();initCreatePreview();},500);
})();
