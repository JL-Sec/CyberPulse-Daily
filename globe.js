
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
  let pixels, day;
  function paintTexture(lightMode) {
    day = lightMode;
    map.fillStyle = day ? '#c1dfe9' : '#102842';
    map.fillRect(0, 0, 720, 360);
    const land = new Path2D(flat.querySelector('path').getAttribute('d') + globe.dataset.polar);
    map.fillStyle = day ? '#527d98' : '#436888';
    map.fill(land, 'evenodd');
    map.strokeStyle = day ? '#355b74' : '#78a2b8';
    map.lineWidth = 0.6;
    map.stroke(land);
    map.strokeStyle = day ? '#b1d1dc' : '#243f5e';
    map.lineWidth = 0.85;
    map.stroke(new Path2D(globe.dataset.borders));
    map.strokeStyle = day ? '#38688135' : '#b4e5f332';
    map.lineWidth = 0.65;
    map.beginPath();
    for (let i = 0; i < 720; i += 30) {
      map.moveTo(i, 0); map.lineTo(i, 360);
      if (i < 360) { map.moveTo(0, i); map.lineTo(720, i); }
    }
    map.stroke();
    pixels = map.getImageData(0, 0, 1440, 720).data;
  }
  paintTexture(document.body.classList.contains('light'));
  window.addEventListener('pulse-theme', event => {
    paintTexture(event.detail);
    draw();
  });

  const rad = Math.PI / 180;
  const targetLon = (Number(figure.dataset.x) / 2 - 180) * rad;
  const targetLat = (90 - Number(figure.dataset.y) / 2) * rad;
  let lon = targetLon, lat = targetLat;
  const r = globe.width / 2;
  const frame = ctx.createImageData(2 * r, 2 * r);

  function draw() {
    const s = Math.sin(lat), c = Math.cos(lat);
    const out = frame.data;
    // Inverse orthographic projection of each visible pixel onto the sphere.
    for (let j = 0; j < 2 * r; j++) {
      const y = 1 - (j + 0.5) / r;
      for (let i = 0; i < 2 * r; i++) {
        const x = (i + 0.5) / r - 1;
        const depth = 1 - x*x - y*y;
        if (depth < 0) continue;
        const z = Math.sqrt(depth);
        const u = ((lon + Math.atan2(x, z*c - y*s)) / rad + 180) * 4;
        const v = (90 - Math.asin(y*c + z*s) / rad) * 4;
        const src = 4 * (Math.min(719, Math.floor(v)) * 1440 + (Math.floor(u) % 1440 + 1440) % 1440);
        const dst = 4 * (j * 2*r + i);
        const sun = Math.max(0, 0.86*z + 0.36*y - 0.36*x);
        const light = day ? 0.69 + 0.4*sun : 0.48 + 0.72*sun;
        const rim = (1-z)**4 * (day ? 0.28 : 1);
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
    const x = r*(1 + Math.cos(targetLat)*Math.sin(delta));
    const y = r*(1 - north*c + forward*s);
    ctx.save();
    ctx.globalAlpha = Math.min(1, facing*8);
    ctx.shadowColor = day ? '#ffffff' : '#30ffe0';
    ctx.shadowBlur = 16;
    ctx.strokeStyle = day ? '#004c48' : '#61ffe1';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x,y,22,0,2*Math.PI); ctx.stroke();
    ctx.fillStyle = day ? '#004c48' : '#61ffe1';
    ctx.beginPath(); ctx.arc(x,y,10,0,2*Math.PI); ctx.fill();
    ctx.strokeStyle = day ? '#ffffff' : '#092439';
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.restore();
  }

  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  let animation, drag;
  let visible = false, idleTimer, idleFrame;
  function stopIdle() {
    clearTimeout(idleTimer);
    cancelAnimationFrame(idleFrame);
  }

  // Limit redraws and keep the marker in sight when starting from centre.
  function scheduleIdle() {
    stopIdle();
    if (!visible || document.hidden || reducedMotion.matches || drag) return;
    idleTimer = setTimeout(() => {
      const origin = lon, start = performance.now();
      let last = start;
      centre.disabled = false;
      centre.textContent = 'Re-centre globe';
      function drift(now) {
        if (!visible || document.hidden || reducedMotion.matches || drag) return;
        if (now - last >= 60) {
          const phase = (now - start) * 2 * Math.PI / 60000;
          lon = origin + 36 * rad * Math.asin(0.97 * Math.sin(phase)) / Math.asin(0.97);
          draw();
          last = now;
        }
        idleFrame = requestAnimationFrame(drift);
      }
      idleFrame = requestAnimationFrame(drift);
    }, 1200);
  }

  function checkVisibility() {
    const rect = globe.getBoundingClientRect();
    const onScreen = rect.bottom > 0 && rect.top < innerHeight && rect.width > 0;
    if (visible !== onScreen) {
      visible = onScreen;
      scheduleIdle();
    }
  }
  // Safari can restore a page without another intersection callback.
  function resume() {
    checkVisibility();
    scheduleIdle();
  }
  window.addEventListener('pageshow', resume);
  window.addEventListener('pagehide', stopIdle);
  document.addEventListener('visibilitychange', resume);
  function motionPreference() {
    if (reducedMotion.matches) position(lon, lat);
    scheduleIdle();
  }
  reducedMotion.addEventListener('change', motionPreference);
  function position(a,b) {
    cancelAnimationFrame(animation);
    lon = a;
    lat = Math.max(-Math.PI/2, Math.min(Math.PI/2, b));
    centre.disabled = lon === targetLon && lat === targetLat;
    centre.textContent = centre.disabled ? 'Drag to rotate' : 'Re-centre globe';
    animation = requestAnimationFrame(draw);
  }
  function reset() { drag = null; position(targetLon, targetLat); scheduleIdle(); }
  centre.onclick = reset;
  globe.onpointerdown = event => {
    if (!event.isPrimary || event.button !== 0) return;
    stopIdle();
    globe.setPointerCapture(event.pointerId);
    position(lon, lat); // A touch brakes any ongoing rotation.
    drag = {id:event.pointerId, x:event.clientX, y:event.clientY,
            time:event.timeStamp, vx:0, vy:0};
  };
  globe.onlostpointercapture = globe.onpointercancel = event => {
    if (drag?.id === event.pointerId) {
      drag = null;
      scheduleIdle();
    }
  };
  globe.onpointermove = event => {
    if (drag?.id !== event.pointerId) return;
    const scale = Math.PI / globe.clientWidth;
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
    const {vx, vy, time} = drag;
    drag = null;
    const pause = event.timeStamp - time;
    const speed = Math.hypot(vx, vy);
    if (reducedMotion.matches || pause > 100 || speed < 0.001) return scheduleIdle();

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
      } else scheduleIdle();
    }
    cancelAnimationFrame(animation);
    animation = requestAnimationFrame(coast);
  };
  globe.onkeydown = event => {
    const step = 10*rad;
    switch (event.key) {
      case 'ArrowLeft': position(lon-step,lat); break;
      case 'ArrowRight': position(lon+step,lat); break;
      case 'ArrowUp': position(lon,lat+step); break;
      case 'ArrowDown': position(lon,lat-step); break;
      case 'Home': reset(); break;
      default: return;
    }
    scheduleIdle();
    event.preventDefault();
  };
  draw();
  flat.setAttribute('hidden', '');
  globe.hidden = centre.hidden = false;
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(checkVisibility).observe(globe);
  } else {
    window.addEventListener('scroll', checkVisibility, {passive:true});
    window.addEventListener('resize', checkVisibility);
  }
  checkVisibility();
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
