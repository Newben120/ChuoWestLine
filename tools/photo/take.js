// Put into the page before its own code (tools/photo.mjs). Hands everything the viewer draws to blender/photo.py:
//  - the shapes as the graphics chip places them (instances, wind, levels and all), caught after the vertex program;
//  - for every dot of the picture the colour, the normal, the roughness and the distance that the fragment program works out.
// Nothing in src/ knows about this.
(() => {
  const P = WebGL2RenderingContext.prototype, own = {}, take = window.photo = { mode: '', draw: null };
  for (const k of ['shaderSource', 'linkProgram', 'getExtension', 'drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) own[k] = P[k];

  // --- programs -------------------------------------------------------------------------------------------------
  const OUT = /layout\(location = 0\) out highp vec4 pc_fragColor;/;
  const more = (text) => {
    if (!OUT.test(text)) return text;
    const lit = /float roughnessFactor/.test(text) && /totalEmissiveRadiance/.test(text) || /#define STANDARD/.test(text), end = text.lastIndexOf('}');
    const give = lit
      ? 'photoA = diffuseColor; photoB = vec4(normal, 1.0 / gl_FragCoord.w); photoC = vec4(totalEmissiveRadiance, floor(clamp(roughnessFactor, 0.0, 1.0) * 255.0) + clamp(metalnessFactor, 0.0, 1.0) * 0.9);'
      : 'photoA = vec4(0.0, 0.0, 0.0, pc_fragColor.a); photoB = vec4(0.0, 0.0, 0.0, 1.0 / gl_FragCoord.w); photoC = vec4(pc_fragColor.rgb, 255.0);';
    return text.slice(0, end).replace(OUT, (m) => `${m}\n${[1, 2, 3].map((i) => `layout(location = ${i}) out highp vec4 photo${' ABC'[i]};`).join('\n')}`) + give + text.slice(end);
  };
  P.shaderSource = function (shader, text) {
    const vertex = this.getShaderParameter(shader, this.SHADER_TYPE) === this.VERTEX_SHADER;
    if (!vertex) text = more(text);
    else if (text.includes('gl_DrawID')) text = text.replaceAll('gl_DrawID', '(photoDraw + gl_DrawID)').replace('uniform mat4 modelMatrix;', 'uniform int photoDraw;\nuniform mat4 modelMatrix;');
    shader.photo = { vertex, text };
    own.shaderSource.call(this, shader, text);
  };
  P.linkProgram = function (program) {
    const text = this.getAttachedShaders(program).find((s) => s.photo?.vertex)?.photo.text ?? '';
    let names = ['gl_Position', ...['vPaint', 'vColor', 'vMapUv', 'vFinish'].filter((n) => new RegExp(`\\b${n}\\b`).test(text))];
    for (;;) {
      this.transformFeedbackVaryings(program, names, this.INTERLEAVED_ATTRIBS);
      own.linkProgram.call(this, program);
      if (this.getProgramParameter(program, this.LINK_STATUS) || names.length < 2) break;
      const log = this.getProgramInfoLog(program), bad = names.slice(1).find((n) => log.includes(n));
      names = bad ? names.filter((n) => n !== bad) : names.slice(0, -1);
    }
    const SIZE = { [this.FLOAT]: 1, [this.FLOAT_VEC2]: 2, [this.FLOAT_VEC3]: 3, [this.FLOAT_VEC4]: 4 };
    program.photo = names.map((n, i) => [n, SIZE[this.getTransformFeedbackVarying(program, i)?.type] ?? 4]);
  };

  // --- draws ----------------------------------------------------------------------------------------------------
  const shape = {};                                                          // how the indices of the draw at hand are found
  const indices = (gl, type, from, count) => {
    const { geometry: g } = take.draw, a = g.index?.array, size = type === gl.UNSIGNED_INT ? 4 : 2;
    if (a?.length) return a.subarray(from / size, from / size + count);
    const out = new (size === 4 ? Uint32Array : Uint16Array)(count);
    gl.getBufferSubData(gl.ELEMENT_ARRAY_BUFFER, from, out);
    return out;
  };
  /** Runs the vertex program over [first, count] and reads back what it gives. @param parts [first, count, draw number] of each */
  const places = (gl, parts, instances) => {
    const program = gl.getParameter(gl.CURRENT_PROGRAM), stride = program.photo.reduce((s, [, n]) => s + n, 0), n = parts.reduce((s, p) => s + p[1], 0) * instances;
    const buffer = gl.createBuffer(), back = gl.createTransformFeedback(), which = parts[0][2] === undefined ? null : gl.getUniformLocation(program, 'photoDraw');
    gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, back);
    gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER, 0, buffer);
    gl.bufferData(gl.TRANSFORM_FEEDBACK_BUFFER, n * stride * 4, gl.STREAM_READ);
    gl.enable(gl.RASTERIZER_DISCARD);
    gl.beginTransformFeedback(gl.POINTS);
    for (const [first, count, i] of parts) {
      if (which) gl.uniform1i(which, i);
      own.drawArraysInstanced.call(gl, gl.POINTS, first, count, instances);
    }
    gl.endTransformFeedback();
    gl.disable(gl.RASTERIZER_DISCARD);
    if (which) gl.uniform1i(which, 0);
    const out = new Float32Array(n * stride);
    gl.getBufferSubData(gl.TRANSFORM_FEEDBACK_BUFFER, 0, out);
    gl.bindBufferBase(gl.TRANSFORM_FEEDBACK_BUFFER, 0, null);
    gl.bindTransformFeedback(gl.TRANSFORM_FEEDBACK, null);
    gl.deleteTransformFeedback(back); gl.deleteBuffer(buffer);
    return { out, names: program.photo, stride };
  };
  const keep = (gl, { out, names, stride }, index, each, instances) => {
    const all = new Uint32Array(index.length * instances);
    for (let k = 0; k < instances; k++) for (let i = 0, o = k * index.length, add = k * each; i < index.length; i++) all[o + i] = index[i] + add;
    take.save({ names, stride, points: out.length / stride }, out, all);
  };
  const go = (gl, name, mode, a) => {
    if (take.mode === 'shapes') {
      if (mode !== gl.TRIANGLES) return;
      const points = take.draw.geometry.attributes.position.count;
      if (name === 'multi') {
        const [counts, c0, type, offsets, o0, n] = a, size = type === gl.UNSIGNED_INT ? 4 : 2, info = new Map(take.draw.object._geometryInfo.map((g) => [g.indexStart, g]));
        const parts = [], index = [];
        let base = 0;
        for (let i = 0; i < n; i++) {
          const from = offsets[o0 + i], g = info.get(from / size);
          if (!g || !counts[c0 + i]) continue;
          parts.push([g.vertexStart, g.vertexCount, i]);
          const own_ = indices(gl, type, from, counts[c0 + i]), moved = new Uint32Array(own_.length);
          for (let k = 0; k < own_.length; k++) moved[k] = own_[k] - g.vertexStart + base;
          index.push(moved); base += g.vertexCount;
        }
        if (!parts.length) return;
        const all = new Uint32Array(index.reduce((s, v) => s + v.length, 0));
        let at = 0;
        for (const v of index) { all.set(v, at); at += v.length; }
        const got = places(gl, parts, 1);
        take.save({ names: got.names, stride: got.stride, points: got.out.length / got.stride }, got.out, all);
      } else if (name.startsWith('drawElements')) {
        const [count, type, from, instances = 1] = a;
        if (count && instances) keep(gl, places(gl, [[0, points]], instances), indices(gl, type, from, count), points, instances);
      } else {
        const [first, count, instances = 1] = a;
        if (count && instances) keep(gl, places(gl, [[first, count]], instances), Uint32Array.from({ length: count }, (_, i) => i), count, instances);
      }
      return;
    }
    take.ready(gl);                                                          // dots: into our own pictures
    if (name === 'multi') own.multi.call(own.by, mode, ...a); else own[name].call(gl, mode, ...a);
  };
  for (const name of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced'])
    P[name] = function (mode, ...a) { if (take.mode && take.draw) go(this, name, mode, a); else if (!take.mode) own[name].call(this, mode, ...a); };
  P.getExtension = function (name) {
    const e = own.getExtension.call(this, name);
    if (name === 'WEBGL_multi_draw' && e && !e.photo) {
      own.multi = e.multiDrawElementsWEBGL; own.by = e; e.photo = true;
      e.multiDrawElementsWEBGL = (mode, ...a) => { if (take.mode && take.draw) go(this, 'multi', mode, a); else if (!take.mode) own.multi.call(e, mode, ...a); };
    }
    return e;
  };

  // --- the picture ----------------------------------------------------------------------------------------------
  const send = (name, head, ...parts) => fetch(`/photo/${name}`, { method: 'POST', headers: { 'x-head': encodeURIComponent(JSON.stringify(head)) }, body: new Blob(parts) }).then((r) => { if (!r.ok) throw new Error(`${name} ${r.status}`); });

  /** @param {number} fine dots of the pictures per dot of the photo, each way @param {number} around metres round the eye of which everything is taken, also what is not seen */
  take.run = async (fine, around) => {
    const { app } = window, { renderer: r, scene, camera } = app, gl = r.getContext(), sent = [], pictures = new Map();
    const W = Math.round(gl.drawingBufferWidth * fine), H = Math.round(gl.drawingBufferHeight * fine), say = [];
    const before = r.renderBufferDirect, seen = app.sky.light.shadow.getFrustum().constructor.prototype, inside = seen.intersectsSphere;
    r.toneMapping = 0; r.outputColorSpace = 'srgb-linear'; r.shadowMap.autoUpdate = false;
    take.mode = ''; r.render(scene, camera);                                 // the programs once more, without the curve of the screen
    const unlit = (m) => m.isShaderMaterial || m.isMeshBasicMaterial, pass = { shapes: (m) => !unlit(m), dots: (m) => !m.transparent || (m.polygonOffset && !unlit(m)), over: (m) => m.transparent && unlit(m) };
    r.renderBufferDirect = function (c, s, g, m, object, group) {
      const sky = object.parent === scene && g.type === 'SphereGeometry';
      if (c !== camera || sky || !(pass[take.mode](m) || (m.stencilWrite && !m.colorWrite && take.mode === 'dots'))) return;
      take.draw = { geometry: g, material: m, object };
      before.call(this, c, s, g, m, object, group);
      take.draw = null;
    };
    // the shapes
    let waiting = 0;
    take.save = (head, points, index) => {
      const { material: m } = take.draw, map = m.map && m.alphaTest ? m.map : null;
      if (map && !pictures.has(map)) pictures.set(map, `map${pictures.size}`);
      Object.assign(head, {
        tint: m.color?.toArray() ?? [1, 1, 1], rough: m.roughness ?? 1, metal: m.metalness ?? 0, opacity: m.transparent ? m.opacity : 1, clear: m.transparent && !m.polygonOffset, sticker: m.polygonOffset && m.polygonOffsetFactor < 0, name: m.name, way: [m.customProgramCacheKey()].map((w) => (w.length < 40 ? w : ''))[0],
        glow: m.emissive ? m.emissive.toArray().map((v) => (m.emissiveMap ? 0 : v * m.emissiveIntensity)) : [0, 0, 0], map: map && pictures.get(map), both: m.side === 2, index: index.length, lid: m.stencilWrite, thing: take.draw.object.name,
      });
      waiting += points.byteLength;
      sent.push(send('shape', head, points, index));
    };
    const eye = camera.getWorldPosition(camera.position.clone()), culled = [];
    scene.traverse((o) => { if (o.frustumCulled) { culled.push(o); o.frustumCulled = false; } });
    seen.intersectsSphere = function (ball) { return inside.call(this, ball) || ball.center.distanceTo(eye) - ball.radius < around; };
    take.mode = 'shapes'; r.render(scene, camera);
    seen.intersectsSphere = inside; for (const o of culled) o.frustumCulled = true;
    await Promise.all(sent);
    say.push(`${sent.length} shapes ${(waiting / 1e6).toFixed(0)} MB`);
    // the pictures with holes
    const frame = gl.createFramebuffer();
    for (const [map, name] of pictures) {
      const { width, height } = map.image ?? map.source.data;
      gl.bindFramebuffer(gl.FRAMEBUFFER, frame);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, r.properties.get(map).__webglTexture, 0);
      const a = new Uint8Array(width * height * 4);
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) { say.push(`${name} cannot be read`); continue; }
      gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, a);
      await send('map', { name, width, height }, a);
    }
    // the dots
    const plate = (format) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, format, W, H); return t; };
    gl.activeTexture(gl.TEXTURE0);
    const plates = [plate(gl.RGBA16F), plate(gl.RGBA32F), plate(gl.RGBA32F)], over = plate(gl.RGBA16F), deep = gl.createRenderbuffer(), A = gl.COLOR_ATTACHMENT0;
    gl.bindRenderbuffer(gl.RENDERBUFFER, deep); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH32F_STENCIL8, W, H);
    const made = (list) => {
      const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      list.forEach((t, i) => t && gl.framebufferTexture2D(gl.FRAMEBUFFER, A + i, gl.TEXTURE_2D, t, 0));
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_STENCIL_ATTACHMENT, gl.RENDERBUFFER, deep);
      gl.drawBuffers(list.map((t, i) => (t ? A + i : gl.NONE)));
      const s = gl.checkFramebufferStatus(gl.FRAMEBUFFER); if (s !== gl.FRAMEBUFFER_COMPLETE) throw new Error(`frame ${s.toString(16)}`);
      return f;
    };
    const f0 = made([null, ...plates]), f1 = made([over]);
    r.resetState();
    const wipe = (f, all) => { gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.disable(gl.SCISSOR_TEST); gl.colorMask(true, true, true, true); gl.depthMask(true); gl.stencilMask(255); gl.clearColor(0, 0, 0, 0); gl.clearDepth(1); gl.clearStencil(0); gl.clear(gl.COLOR_BUFFER_BIT | (all ? gl.DEPTH_BUFFER_BIT | gl.STENCIL_BUFFER_BIT : 0)); };
    wipe(f0, true); wipe(f1, false); r.resetState();
    take.ready = () => {
      const { material: m } = take.draw, sticker = m.transparent && take.mode === 'dots';
      gl.bindFramebuffer(gl.FRAMEBUFFER, take.mode === 'dots' ? f0 : f1);
      gl.viewport(0, 0, W, H); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
      if (take.mode === 'dots') {
        gl.drawBuffers(m.colorWrite ? [gl.NONE, A + 1, sticker ? gl.NONE : A + 2, sticker ? gl.NONE : A + 3] : [gl.NONE, gl.NONE, gl.NONE, gl.NONE]);
        if (sticker) { gl.enable(gl.BLEND); gl.blendEquation(gl.FUNC_ADD); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); } else gl.disable(gl.BLEND);
      } else {
        gl.depthMask(false); gl.enable(gl.BLEND); gl.blendEquation(gl.FUNC_ADD);
        gl.blendFuncSeparate(m.blending === 5 ? gl.ONE : gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      }
    };
    for (take.mode of ['dots', 'over']) { r.render(scene, camera); r.resetState(); }
    const error = gl.getError(); if (error) say.push(`gl error ${error.toString(16)}`);
    const row = Math.max(1, Math.floor(4e7 / (W * 16)));
    for (const [name, f, i] of [['colour', f0, 1], ['normal', f0, 2], ['glow', f0, 3], ['over', f1, 0]]) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.readBuffer(A + i);
      for (let y = 0; y < H; y += row) {
        const h = Math.min(row, H - y), a = new Float32Array(W * h * 4);
        gl.readPixels(0, y, W, h, gl.RGBA, gl.FLOAT, a);
        await send('dots', { name, y }, a);
      }
    }
    const m = camera.matrixWorld.elements, p = camera.projectionMatrix.elements, { sky } = app;
    await send('end', { W, H, width: gl.drawingBufferWidth, height: gl.drawingBufferHeight, matrix: [...m], p00: p[0], p11: p[5], p8: p[8], p9: p[9], sun: sky.toSun.toArray(), fog: scene.fog.density, haze: scene.fog.color.toArray(), room: app.cameras.room, time: app.now, pictures: [...pictures.values()] });
    take.mode = 'done';
    return say.join(', ');
  };
})();
