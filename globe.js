
(() => {
  const figure = document.querySelector('.locator');
  const globe = figure.querySelector('canvas');
  const flat = figure.querySelector('svg');
  const centre = figure.querySelector('.centre');
  const ctx = globe.getContext('2d');
  if (!ctx || typeof Path2D === 'undefined') return;

  // Paint the existing equirectangular map once, at two pixels per map unit.
  const texture = document.createElement('canvas');
  texture.width = 1440;
  texture.height = 720;
  const map = texture.getContext('2d');
  if (!map) return;
  map.scale(2, 2);
  map.fillStyle = '#102842';
  map.fillRect(0, 0, 720, 360);
  const land = new Path2D(flat.querySelector('path').getAttribute('d') + globe.dataset.polar);
  map.fillStyle = '#436888';
  map.fill(land, 'evenodd');
  map.strokeStyle = '#78a2b8';
  map.lineWidth = 0.6;
  map.stroke(land);
  map.strokeStyle = '#243f5e';
  map.lineWidth = 0.85;
  map.stroke(new Path2D(globe.dataset.borders));
  map.strokeStyle = '#b4e5f332';
  map.lineWidth = 0.65;
  for (let i = 0; i < 720; i += 30) {
    map.moveTo(i, 0); map.lineTo(i, 360);
    if (i < 360) { map.moveTo(0, i); map.lineTo(720, i); }
  }
  map.stroke();
  const pixels = map.getImageData(0, 0, 1440, 720).data;
  const rad = Math.PI / 180;
  const targetLon = (Number(figure.dataset.x) / 2 - 180) * rad;
  const targetLat = (90 - Number(figure.dataset.y) / 2) * rad;
  let lon = targetLon, lat = targetLat;
  const r = globe.width / 2;
  const magnification = 2.5;
  let zoom = 1;
  const frame = ctx.createImageData(2 * r, 2 * r);

  function draw() {
    const s = Math.sin(lat), c = Math.cos(lat);
    const out = frame.data;
    // Inverse orthographic projection of each visible pixel onto the sphere.
    for (let j = 0; j < 2 * r; j++) {
      const y = (1 - (j + 0.5) / r) / zoom;
      for (let i = 0; i < 2 * r; i++) {
        const x = ((i + 0.5) / r - 1) / zoom;
        const depth = 1 - x*x - y*y;
        if (depth < 0) continue;
        const z = Math.sqrt(depth);
        const u = ((lon + Math.atan2(x, z*c - y*s)) / rad + 180) * 4;
        const v = (90 - Math.asin(y*c + z*s) / rad) * 4;
        const src = 4 * (Math.min(719, Math.floor(v)) * 1440 + (Math.floor(u) % 1440 + 1440) % 1440);
        const dst = 4 * (j * 2*r + i);
        const light = 0.48 + 0.72 * Math.max(0, 0.86*z + 0.36*y - 0.36*x);
        const rim = (1-z)**4;
        out[dst] = pixels[src]*light + rim*44;
        out[dst+1] = pixels[src+1]*light + rim*150;
        out[dst+2] = pixels[src+2]*light + rim*165;
        out[dst+3] = 255;
      }
    }
    ctx.putImageData(frame, 0, 0);
    const delta = targetLon - lon;
    const north = Math.sin(targetLat), forward = Math.cos(targetLat)*Math.cos(delta);
    const facing = north*s + forward*c;
    if (facing <= 0) return;
    const x = r*(1 + zoom*Math.cos(targetLat)*Math.sin(delta));
    const y = r*(1 - zoom*(north*c - forward*s));
    ctx.save();
    ctx.globalAlpha = Math.min(1, facing*8);
    ctx.shadowColor = '#30ffe0';
    ctx.shadowBlur = 16;
    ctx.strokeStyle = '#61ffe1';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x,y,22,0,2*Math.PI); ctx.stroke();
    ctx.fillStyle = '#61ffe1';
    ctx.beginPath(); ctx.arc(x,y,10,0,2*Math.PI); ctx.fill();
    ctx.strokeStyle = '#092439';
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.restore();
  }

  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let animation, drag, tap;
  const hint = document.createElement('small');
  hint.className = 'zoom-hint';
  figure.append(hint);

  function setZoom(value) {
    zoom = value;
    if (zoom === 1) frame.data.fill(0);
    const touch = matchMedia('(pointer: coarse)').matches;
    hint.textContent = zoom === 1
      ? (touch ? 'Double-tap to zoom in' : 'Double-click to zoom in')
      : (touch ? 'Tap to zoom out' : 'Click to zoom out');
    globe.title = zoom === 1 ? 'Double-click to zoom in (+)' : 'Click to zoom out (−)';
    globe.setAttribute('aria-label', 'Globe for ' + figure.querySelector('strong').textContent +
      '. Use arrows to rotate, plus and minus to zoom, Home to reset. Zoom ' + zoom + '×.');
    position(lon, lat);
  }

  function clearTap() {
    clearTimeout(tap?.timer);
    tap = null;
  }

  function handleTap(event) {
    const x = event.clientX, y = event.clientY;
    if (tap && tap.type === event.pointerType && Math.hypot(x-tap.x, y-tap.y) < 24) {
      clearTap();
      if (zoom !== 1) return;
      // Invert the projection so the tapped country moves to the centre.
      const rect = globe.getBoundingClientRect();
      const u = 2*(x-rect.left)/rect.width - 1;
      const v = 1 - 2*(y-rect.top)/rect.height;
      const z = Math.sqrt(Math.max(0, 1-u*u-v*v));
      const s = Math.sin(lat), c = Math.cos(lat);
      lon += Math.atan2(u, z*c-v*s);
      lat = Math.asin(Math.min(1, Math.max(-1, v*c+z*s)));
      setZoom(magnification);
      return;
    }
    clearTap();
    tap = {x, y, type:event.pointerType, timer:setTimeout(() => {
      tap = null;
      if (zoom !== 1 && !drag) setZoom(1);
    }, 330)};
  }
  function position(a,b) {
    cancelAnimationFrame(animation);
    lon = a;
    lat = Math.max(-Math.PI/2, Math.min(Math.PI/2, b));
    centre.disabled = zoom === 1 && lon === targetLon && lat === targetLat;
    centre.textContent = centre.disabled ? 'Drag to rotate' : 'Re-centre globe';
    animation = requestAnimationFrame(draw);
  }
  function reset() {
    clearTap();
    drag = null;
    lon = targetLon;
    lat = targetLat;
    setZoom(1);
  }
  centre.onclick = reset;
  globe.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    globe.setPointerCapture(event.pointerId);
    position(lon, lat); // A touch brakes any ongoing rotation.
    drag = {id:event.pointerId, x:event.clientX, y:event.clientY,
            time:event.timeStamp, vx:0, vy:0};
  };
  globe.onlostpointercapture = globe.onpointercancel = event => {
    if (drag?.id === event.pointerId) drag = null;
  };
  globe.onpointermove = event => {
    if (drag?.id !== event.pointerId) return;
    if (!drag.moved) {
      if (Math.hypot(event.clientX-drag.x, event.clientY-drag.y) < 5) return;
      drag.moved = true;
      clearTap();
    }
    const scale = Math.PI / (globe.clientWidth * zoom);
    const dx = (drag.x - event.clientX) * scale;
    const dy = (event.clientY - drag.y) * scale;
    const dt = Math.max(1, event.timeStamp - drag.time);
    // Smooth the last few pointer samples, in radians per millisecond.
    const weight = 1 - Math.exp(-dt / 40);
    drag.vx += weight * (dx / dt - drag.vx);
    drag.vy += weight * (dy / dt - drag.vy);
    drag.x = event.clientX;
    drag.y = event.clientY;
    drag.time = event.timeStamp;
    position(lon + dx, lat + dy);
  };
  globe.onpointerup = event => {
    if (drag?.id !== event.pointerId) return;
    const {vx, vy, time, moved} = drag;
    drag = null;
    if (!moved) {
      if (event.timeStamp - time < 400) handleTap(event);
      return;
    }
    const pause = event.timeStamp - time;
    const speed = Math.hypot(vx, vy);
    if (reducedMotion.matches || pause > 100 || speed < 0.001) return;

    // Integrate exponential drag from release so frame rate cannot change travel.
    const decay = 360;
    const gain = Math.min(1, 0.008 / speed) * Math.exp(-pause / 65);
    const start = performance.now(), a = lon, b = lat;
    centre.disabled = false;
    centre.textContent = "Re-centre globe";
    function coast(now) {
      const remaining = Math.exp(-Math.max(0, now-start) / decay);
      const travel = gain * decay * (1 - remaining);
      lon = a + vx * travel;
      lat = Math.max(-Math.PI/2, Math.min(Math.PI/2, b + vy * travel));
      draw();
      if (!reducedMotion.matches && speed * gain * remaining > 0.00008) {
        animation = requestAnimationFrame(coast);
      }
    }
    cancelAnimationFrame(animation);
    animation = requestAnimationFrame(coast);
  };
  globe.onkeydown = event => {
    clearTap();
    const step = 10*rad/zoom;
    switch (event.key) {
      case 'ArrowLeft': position(lon-step,lat); break;
      case 'ArrowRight': position(lon+step,lat); break;
      case 'ArrowUp': position(lon,lat+step); break;
      case 'ArrowDown': position(lon,lat-step); break;
      case '+': case '=': setZoom(magnification); break;
      case '-': case 'Escape': setZoom(1); break;
      case 'Home': reset(); break;
      default: return;
    }
    event.preventDefault();
  };
  draw();
  flat.setAttribute('hidden', '');
  globe.hidden = centre.hidden = false;
  reset();
  if (!reducedMotion.matches) {
    const start = performance.now();
    function enter(now) {
      if (drag) { position(lon,lat); return; }
      const remaining = Math.max(0,1-(now-start)/760);
      lon = targetLon - remaining**3 * 0.65;
      draw();
      if (remaining) animation = requestAnimationFrame(enter);
    }
    cancelAnimationFrame(animation);
    animation = requestAnimationFrame(enter);
  }
})();
