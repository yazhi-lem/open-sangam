package dev.yazhi.avai.core

import dev.yazhi.avai.core.tamil.LetterKind
import dev.yazhi.avai.core.tamil.tamilLetters
import dev.yazhi.avai.core.yaappu.Asai.NER
import dev.yazhi.avai.core.yaappu.Asai.NIRAI
import dev.yazhi.avai.core.yaappu.IYARSEER_VENTHALAI
import dev.yazhi.avai.core.yaappu.NERONDRU_AASIRIYATHALAI
import dev.yazhi.avai.core.yaappu.PaForm
import dev.yazhi.avai.core.yaappu.VENSEER_VENTHALAI
import dev.yazhi.avai.core.yaappu.analyse
import dev.yazhi.avai.core.yaappu.asaiOf
import dev.yazhi.avai.core.yaappu.etukai
import dev.yazhi.avai.core.yaappu.monai
import dev.yazhi.avai.core.yaappu.seerName
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class YaappuTest {
    @Test fun lettersSplitUyirMeiAndMei() {
        val l = tamilLetters("கண்ணா")
        assertEquals(listOf("க", "ண்", "ணா"), l.map { it.text })
        assertEquals(listOf(LetterKind.UYIRMEI, LetterKind.MEI, LetterKind.UYIRMEI), l.map { it.kind })
        assertTrue(l[2].isLong)
        assertEquals('ஔ', tamilLetters("ஔவை")[0].vowel)
    }

    @Test fun asaiFollowsKurilNedilOttru() {
        assertEquals(listOf(NER), asaiOf("நாள்"))
        assertEquals(listOf(NIRAI), asaiOf("மலர்"))
        assertEquals(listOf(NER, NER), asaiOf("காசு"))
        assertEquals(listOf(NIRAI, NER), asaiOf("பிறப்பு"))
        // அகர முதல எழுத்தெல்லாம் ஆதி / பகவன் முதற்றே உலகு
        assertEquals(listOf(NIRAI, NER), asaiOf("அகர"))
        assertEquals(listOf(NIRAI, NER), asaiOf("முதல"))
        assertEquals(listOf(NIRAI, NER, NER), asaiOf("எழுத்தெல்லாம்"))
        assertEquals(listOf(NER, NER), asaiOf("ஆதி"))
        assertEquals(listOf(NIRAI, NER), asaiOf("பகவன்"))
        assertEquals(listOf(NIRAI, NER), asaiOf("முதற்றே"))
        assertEquals(listOf(NIRAI), asaiOf("உலகு").take(1))
    }

    @Test fun seerNames() {
        assertEquals("தேமா", seerName(listOf(NER, NER)))
        assertEquals("புளிமா", seerName(listOf(NIRAI, NER)))
        assertEquals("கருவிளம்", seerName(listOf(NIRAI, NIRAI)))
        assertEquals("கூவிளம்", seerName(listOf(NER, NIRAI)))
        assertEquals("புளிமாங்காய்", seerName(listOf(NIRAI, NER, NER)))
        assertEquals("கருவிளங்கனி", seerName(listOf(NIRAI, NIRAI, NIRAI)))
    }

    @Test fun firstKuralHoldsAsVenba() {
        val r = analyse("அகர முதல எழுத்தெல்லாம் ஆதி\nபகவன் முதற்றே உலகு.", PaForm.KURAL_VENBA)
        assertEquals(listOf(4, 3), r.lines.map { it.seers.size })
        assertEquals("புளிமாங்காய்", r.seers[2].vaaypaadu)
        assertEquals(VENSEER_VENTHALAI, r.thalai[2].name)   // காய் முன் நேர்
        assertEquals(IYARSEER_VENTHALAI, r.thalai[3].name)  // மா முன் நிரை
        assertTrue(r.holds, r.faults.joinToString())
    }

    @Test fun brokenVenbaIsReported() {
        val r = analyse("கடல் அலை கரை வந்து\nமீண்டும் கடல் சென்று போனது", PaForm.KURAL_VENBA)
        assertFalse(r.holds)
        assertTrue(r.faults.any { "ஈற்றடியில்" in it })
    }

    @Test fun aasiriyaThalai() {
        val r = analyse("நாடன் கேண்மை", PaForm.PUTHUKAVITHAI)
        assertEquals(NERONDRU_AASIRIYATHALAI, r.thalai.single().name) // மா முன் நேர்
    }

    @Test fun etukaiAndMonai() {
        assertTrue(etukai("அகர", "பகவன்"))       // second letter க, both first letters short
        assertFalse(etukai("ஆதி", "பகவன்"))
        assertTrue(monai("முதல", "மொழி"))         // ம + உ/ஒ group
        assertTrue(monai("தலை", "சாரல்"))         // ச/த kin
        assertFalse(monai("கடல்", "நிலம்"))
    }
}
