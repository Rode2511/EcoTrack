/* Public map information. The same park.json is read by the Python geofence engine. */
(() => {
  'use strict';
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const colors = {protected:'#967327', restricted:'#ae5149', public:'#287b62'};
  const symbols = {
    home:'m3 10 9-7 9 7v11H3z M9 21v-8h6v8',
    landmark:'M3 21h18 M4 9h16 M6 9v12 M12 9v12 M18 9v12 M3 7l9-5 9 5z',
    crane:'M9 22V3 M5 22h8 M3 5h18 M9 2l11 3 M19 5v8h-3v3',
    mountain:'m2 20 7-14 4 7 3-5 6 12z M6 12l3 2 3-2',
    water:'M2 15q3-4 6 0t6 0t8 0 M2 20q3-4 6 0t6 0t8 0 M12 2c0 0-4 5-4 7a4 4 0 0 0 8 0c0-2-4-7-4-7'
  };
  const api = {
    data: null,
    async load() {
      const response = await fetch('park.json', {cache:'no-cache'});
      if (!response.ok) throw Error('No se pudo cargar el catálogo del parque.');
      this.data = await response.json();
    },
    zone(id) { return this.data.zones.find(zone => zone.id === id); },
    point(id) { return this.data.points.find(point => point.id === id); },
    name(id) { return this.zone(id)?.name || 'Sin zona'; },
    boundary() { return this.data.boundary.map(point => point.join(',')).join(' '); },
    zonesSvg(prefix, detailed = false) {
      return `<defs>${['protected','restricted'].map(type => `<pattern id="${prefix}-${type}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(${type==='protected'?45:-45})"><path d="M0 0V8" stroke="${colors[type]}" stroke-width="2" opacity=".4"/></pattern>`).join('')}</defs>` +
        this.data.zones.map(zone => `<g class="zone-shape" data-zone="${zone.id}" role="button" tabindex="0" aria-label="${escape(zone.name)}: ${escape(zone.access)}">
          <title>${escape(zone.name)} · ${escape(zone.access)} · Perímetro ilustrativo</title>
          <polygon points="${zone.polygon.map(p=>p.join(',')).join(' ')}" fill="${colors[zone.type]}" fill-opacity=".10" stroke="${colors[zone.type]}" stroke-width="1.8" stroke-dasharray="${zone.restricted?'6 3':'none'}"/>
          ${zone.restricted?`<polygon points="${zone.polygon.map(p=>p.join(',')).join(' ')}" fill="url(#${prefix}-${zone.type})"/>`:''}
          <text x="${zone.label[0]}" y="${zone.label[1]}" class="zone-label" text-anchor="middle" fill="${colors[zone.type]}">${escape(zone.short)}</text>
          ${detailed?`<text x="${zone.label[0]}" y="${zone.label[1]+13}" class="zone-label zone-access" text-anchor="middle" fill="${colors[zone.type]}">${zone.restricted?'Restringido':'Uso público'}</text>`:''}
        </g>`).join('');
    },
    pointsSvg(detailed = false) {
      return this.data.points.map(point => `<g class="poi-marker" data-poi="${point.id}" role="button" tabindex="0" aria-label="${escape(point.name)}, ${escape(point.category)}">
        <title>${escape(point.name)} · ${escape(point.access)}</title>
        <g transform="translate(${point.position.join(' ')})"><circle r="14" fill="white" stroke="${point.zoneId?'#ae5149':'#537769'}" stroke-width="1.4"/><path d="${symbols[point.icon]}" transform="translate(-8 -8) scale(.67)" fill="none" stroke="${point.zoneId?'#ae5149':'#355e50'}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></g>
        ${detailed?`<text x="${point.label[0]}" y="${point.label[1]}" text-anchor="${point.anchor}" class="poi-label">${escape(point.short)}</text>`:''}
      </g>`).join('');
    },
    legend() {
      return `<div class="territory-legend" aria-label="Leyenda de zonas y referencias"><span><i class="swatch public"></i>Uso público</span><span><i class="swatch protected"></i>Conservación</span><span><i class="swatch restricted"></i>Acceso restringido</span><span><i class="swatch poi"></i>Punto de interés</span><span><i class="swatch boundary"></i>Límite ilustrativo</span></div>`;
    },
    controls(showZones, showPoints) {
      return `<div class="map-layers"><strong>Capas del mapa</strong><label><input type="checkbox" data-layer="zones" ${showZones?'checked':''}> Zonas delimitadas</label><label><input type="checkbox" data-layer="points" ${showPoints?'checked':''}> Puntos de interés</label></div>`;
    },
    directory() {
      return `<section class="territory-section"><div class="section-intro"><h2>Zonas y condiciones de acceso</h2><p>Selecciona un área para conocer su regla y el alcance de la demostración.</p></div><div class="zone-cards">${this.data.zones.map(zone => `<button class="zone-card ${zone.type}" data-zone="${zone.id}"><span class="zone-category">${escape(zone.typeLabel)}</span><h3>${escape(zone.name)}</h3><span class="access-label">${escape(zone.access)}</span><p>${escape(zone.rule)}</p><span class="zone-link">Consultar zona</span></button>`).join('')}</div></section>
      <section class="territory-section"><div class="section-intro"><h2>Lugares que cuentan la historia del parque</h2><p>Referencias naturales, culturales y de orientación. Su ubicación en este plano es de ejemplo.</p></div><div class="poi-cards">${this.data.points.map(point => `<button class="poi-card" data-poi="${point.id}"><span class="poi-symbol"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${symbols[point.icon]}"/></svg></span><span><small>${escape(point.category)}</small><strong>${escape(point.name)}</strong></span><span class="poi-info" aria-hidden="true">i</span></button>`).join('')}</div></section>`;
    },
    publicMap(trails) {
      return `<svg class="public-park-map" viewBox="60 0 680 570" role="group" aria-label="Mapa de demostración con zonas delimitadas y puntos de interés"><rect x="60" width="680" height="570" fill="#edf2e8"/><polygon points="${this.boundary()}" fill="#e0e9d5" stroke="#9cb18d" stroke-dasharray="6 5"/>${this.zonesSvg('public',true)}${trails.map(t=>`<path d="M${t.points.map(p=>p.join(' ')).join(' L')}" class="map-path" stroke="${t.color}"/>`).join('')}${this.pointsSvg(true)}</svg>${this.legend()}<p class="map-disclaimer">Plano ilustrativo. Consulta al parque los accesos, cierres y delimitaciones vigentes.</p>`;
    }
  };
  window.ParkLayers = api;
})();
