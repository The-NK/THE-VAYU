package com.vayu.agent

import com.vayu.agent.ui.DisplayLocale
import com.vayu.agent.ui.displayKnown
import com.vayu.agent.ui.displayStatus
import com.vayu.agent.ui.uiCopy
import com.vayu.agent.ui.command.CommandViewModel
import com.vayu.agent.ui.command.assistantStatus
import com.vayu.agent.ui.command.VayuUiState
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Test

class UiCopyTest {
    @Test
    fun englishKeepsTheActionLabelsUsedByTheProduct() {
        val copy = uiCopy(DisplayLocale.EN)
        assertEquals("Run in Agent mode", copy.runInAgentMode)
        assertEquals("Stop", copy.stop)
        assertEquals("Approve & Execute", copy.approveAndExecute)
        assertEquals("Put windows back", copy.putWindowsBack)
        assertEquals("Display language", copy.displayLanguage)
    }

    @Test
    fun longStringAndArabicCatalogsChangeVisibleActions() {
        val english = uiCopy(DisplayLocale.EN)
        val longer = uiCopy(DisplayLocale.EN_XA)
        val arabic = uiCopy(DisplayLocale.AR_XA)
        assertNotEquals(english.stop, longer.stop)
        assertNotEquals(english.runInAgentMode, arabic.runInAgentMode)
        assertEquals("إيقاف", arabic.stop)
        assertEquals("Idle", assistantStatus(VayuUiState(), listening = false))
        assertEquals("خامل", displayStatus(arabic, "Idle"))
    }

    @Test
    fun displayLocaleStaysIndependentOfVoiceAndSurvivesSignOutShape() {
        val model = CommandViewModel()
        model.setDisplayLocale(DisplayLocale.AR_XA)
        assertEquals(DisplayLocale.AR_XA, model.uiState.value.displayLocale)
        assertEquals(DisplayLocale.EN, DisplayLocale.fromWire("unknown"))
        assertEquals(DisplayLocale.EN_XA, DisplayLocale.fromWire("en-XA"))
        assertEquals(DisplayLocale.TE, DisplayLocale.fromWire("te"))
        assertEquals("తెలుగు", uiCopy(DisplayLocale.TE).localeTelugu)
        assertNotEquals(uiCopy(DisplayLocale.EN).stop, uiCopy(DisplayLocale.TE).stop)
    }

    @Test
    fun knownBannersStayEnglishInStateAndFollowDisplayLocaleOnScreen() {
        val banner = "Session expired. Pair again."
        assertEquals(banner, displayKnown(DisplayLocale.EN, banner))
        assertEquals("[$banner · long label]", displayKnown(DisplayLocale.EN_XA, banner))
        assertEquals("انتهت الجلسة. اربط مرة أخرى.", displayKnown(DisplayLocale.AR_XA, banner))
        assertEquals("Engine said this.", displayKnown(DisplayLocale.AR_XA, "Engine said this."))
        assertEquals(
            "لم يكتمل مسح الذاكرة. الذاكرة المخزّنة كما هي.",
            displayKnown(DisplayLocale.AR_XA, "Memory wipe did not finish. Stored memory is unchanged.")
        )
        assertEquals(
            "[The permission change did not finish. Check Safety. · long label]",
            displayKnown(DisplayLocale.EN_XA, "The permission change did not finish. Check Safety.")
        )
        val model = CommandViewModel()
        model.setDisplayLocale(DisplayLocale.AR_XA)
        assertEquals(DisplayLocale.AR_XA, com.vayu.agent.ui.DisplayLocaleStore.current)
    }
}
