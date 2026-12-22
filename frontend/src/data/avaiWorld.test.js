import test from 'node:test'
import assert from 'node:assert/strict'
import {
  WORLD_HECTARES,
  WORLD_ZONES,
  biomeWeights,
  islandCoastRadius,
  islandElevation,
  scatterInSector,
  sectorArea,
  seeded,
  worldLayout,
  zoneHectares,
} from './avaiWorld.js'
import { COPY } from './avaiCouncil.js'

test('the brief’s shares fill exactly thirty hectares', () => {
  assert.equal(WORLD_ZONES.reduce((s, z) => s + z.share, 0), 100)
  assert.ok(Math.abs(WORLD_ZONES.reduce((s, z) => s + zoneHectares(z), 0) - WORLD_HECTARES) < 1e-9)
  assert.equal(zoneHectares(WORLD_ZONES.find((z) => z.id === 'kurinji')), 3.6)
})

test('every zone gets its own area, and the ring closes', () => {
  const { hub, outerRadius, sectors } = worldLayout()
  assert.ok(Math.abs(Math.PI * hub.radius ** 2 - 36000) < 1e-6)
  const sweep = sectors.reduce((s, z) => s + (z.end - z.start), 0)
  assert.ok(Math.abs(sweep - Math.PI * 2) < 1e-9)
  for (const z of sectors) {
    assert.ok(Math.abs(sectorArea(z, hub.radius, outerRadius) - zoneHectares(z) * 10000) < 1e-6, z.id)
  }
})

test('the welcome garden is centred on the entry axis', () => {
  const { sectors } = worldLayout(1.2)
  assert.equal(sectors[0].id, 'welcome')
  assert.ok(Math.abs(sectors[0].mid - 1.2) < 1e-9)
})

test('scattered planting stays inside its zone', () => {
  const { hub, outerRadius, sectors } = worldLayout()
  const rand = seeded(7)
  for (const z of sectors) {
    for (const p of scatterInSector(z, hub.radius, outerRadius, 50, rand)) {
      assert.ok(p.r > hub.radius && p.r < outerRadius)
      assert.ok(p.theta >= z.start && p.theta <= z.end, z.id)
    }
  }
})

test('every zone has a Tamil name and theme', () => {
  for (const z of WORLD_ZONES) {
    assert.ok(COPY.world.zones[z.id]?.name, z.id)
    assert.ok(COPY.world.zones[z.id]?.theme, z.id)
  }
})

test('island terrain stays level at the central Mandapam, smudges biome weights, and slopes into the sea', () => {
  const layout = worldLayout()
  assert.ok(Math.abs(islandElevation(0, 0, layout)) < 0.2, 'central hub stays level')
  assert.ok(Math.abs(islandElevation(60, 0, layout)) < 0.2, 'podium footprint stays level')
  const coast = islandCoastRadius(0, layout)
  assert.ok(coast > layout.hub.radius + 100)
  assert.ok(islandElevation(coast + 50, 0, layout) < -3, 'slopes below sea level outside coast')
  const w = biomeWeights(180, 40, layout)
  const sum = Object.values(w).reduce((a, b) => a + b, 0)
  assert.ok(Math.abs(sum - 1) < 1e-6, 'smudged biome weights normalize to 1')
})
