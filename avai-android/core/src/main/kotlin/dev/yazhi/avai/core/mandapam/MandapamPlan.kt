package dev.yazhi.avai.core.mandapam

import dev.yazhi.avai.core.pulavar.Pulavar
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.pow
import kotlin.math.roundToInt
import kotlin.math.sin

/**
 * The அவை மண்டபம் as a flat plan, in metres from the centre (x right, y down).
 *
 * The numbers are the same as the web hall's `mandapamPlan.js`: a 136 m lotus
 * plinth, three pillared layers of 140 + 100 + 60 = 300 pillars, the debate
 * circle with five pulavar seats around the குத்துவிளக்கு, and, outside the
 * plinth, the six திணை grounds. The app draws it and asks [hit] what a tap
 * landed on; nothing here knows about Android, so it is tested on the JVM.
 */
object MandapamPlan {
    data class Point(val x: Double, val y: Double)
    data class PillarLayer(val id: String, val count: Int, val deckRadius: Double, val ringRadii: List<Double>)
    data class Seat(val pulavar: Pulavar, val x: Double, val y: Double, val angle: Double)
    data class Zone(val thinaiKey: String, val start: Double, val sweep: Double) {
        val mid: Double get() = start + sweep / 2
    }

    /** What a tap landed on. */
    sealed interface Target {
        data class SeatOf(val pulavar: Pulavar) : Target
        data object Lamp : Target
        data class Ground(val thinaiKey: String) : Target
        /** The peak layer, seen from the whole-hall view: the app zooms in. */
        data object Peak : Target
    }

    const val PETALS = 8
    const val PLINTH = 68.0
    val STEPS = listOf(64.5, 62.5, 60.5)

    val LAYERS = listOf(
        PillarLayer("tier1", 140, 60.5, listOf(46.5, 52.5, 58.2)),
        PillarLayer("tier2", 100, 44.6, listOf(32.8, 39.8)),
        PillarLayer("tier3", 60, 30.2, listOf(15.5, 23.2)),
    )

    const val DEBATE_CIRCLE = 11.2
    const val SEAT_RADIUS = 7.2
    const val LAMP_RADIUS = 1.8

    /** The திணை grounds ring the plinth from here to [WORLD]. */
    const val GROUND_INNER = 72.0
    const val WORLD = 94.0

    val ZONES: List<Zone> = listOf("kurinji", "mullai", "marutam", "neytal", "palai", "puram").let { keys ->
        val sweep = 2 * PI / keys.size
        keys.mapIndexed { i, k -> Zone(k, -PI / 2 - sweep / 2 + i * sweep, sweep) }
    }

    /** Radius of the lotus outline at [theta]: [petals] rounded lobes, notches [depth] deep. */
    fun lotusRadius(theta: Double, radius: Double, petals: Int = PETALS, depth: Double = 0.12): Double {
        val lobe = abs(cos(petals / 2.0 * theta)).pow(0.6)
        return radius * (1 - depth + depth * lobe)
    }

    fun lotusOutline(radius: Double, segments: Int = 96): List<Point> = List(segments) { i ->
        val t = i.toDouble() / segments * 2 * PI
        val r = lotusRadius(t, radius)
        Point(cos(t) * r, sin(t) * r)
    }

    /** Pillars per ring, proportional to ring length, adding up to the layer's count. */
    fun ringCounts(layer: PillarLayer): List<Int> {
        val total = layer.ringRadii.sum()
        val counts = layer.ringRadii.dropLast(1).map { (layer.count * it / total).roundToInt() }
        return counts + (layer.count - counts.sum())
    }

    /** All 300 pillars. Each ring is turned half a bay so no pillar blocks an entry axis. */
    fun pillars(): List<Point> = LAYERS.flatMap { layer ->
        layer.ringRadii.zip(ringCounts(layer)).flatMap { (r, n) ->
            List(n) { i ->
                val t = (i + 0.5) / n * 2 * PI
                Point(cos(t) * r, sin(t) * r)
            }
        }
    }

    /** One seat per pulavar, evenly round the lamp, the first facing the western entry. */
    fun seats(): List<Seat> = Pulavar.entries.mapIndexed { i, p ->
        val a = PI + i.toDouble() / Pulavar.entries.size * 2 * PI
        Seat(p, cos(a) * SEAT_RADIUS, sin(a) * SEAT_RADIUS, a)
    }

    /**
     * What is at ([x], [y]). [tolerance] is the touch slop in metres (the app
     * turns its 24 dp into metres at the current zoom). In the whole-hall view
     * ([peak] false) the seats are too small to aim at, so the debate circle
     * as a whole answers [Target.Peak].
     */
    fun hit(x: Double, y: Double, tolerance: Double, peak: Boolean): Target? {
        val d = hypot(x, y)
        if (peak) {
            seats().minByOrNull { hypot(x - it.x, y - it.y) }
                ?.takeIf { hypot(x - it.x, y - it.y) <= 1.6 + tolerance }
                ?.let { return Target.SeatOf(it.pulavar) }
            if (d <= LAMP_RADIUS + tolerance) return Target.Lamp
            return null
        }
        if (d <= DEBATE_CIRCLE + tolerance) return Target.Peak
        if (d in GROUND_INNER..WORLD) {
            val a = normalise(atan2(y, x))
            return ZONES.firstOrNull { normalise(a - it.start) < it.sweep }?.let { Target.Ground(it.thinaiKey) }
        }
        return null
    }

    private fun normalise(a: Double): Double = ((a % (2 * PI)) + 2 * PI) % (2 * PI)
}
