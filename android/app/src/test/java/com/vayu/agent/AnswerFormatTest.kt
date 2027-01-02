package com.vayu.agent

import com.vayu.agent.ui.AnswerBlock
import com.vayu.agent.ui.formatAnswer
import com.vayu.agent.ui.safeAnswerHref
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AnswerFormatTest {
    @Test
    fun plainProseStaysOneParagraph() {
        val blocks = formatAnswer("The note is saved.")
        assertEquals(1, blocks.size)
        assertTrue(blocks[0] is AnswerBlock.Prose)
        assertEquals("The note is saved.", (blocks[0] as AnswerBlock.Prose).text)
    }

    @Test
    fun structuredAnswerKeepsCodeAndEquationExact() {
        val source = """
            # Notes
            - first item

            | Name | Value |
            | --- | --- |
            | alpha | 1 |

            ```
            const ready = true;
            ```

            ${'$'}${'$'}E = mc^2${'$'}${'$'}
        """.trimIndent()
        val blocks = formatAnswer(source)
        assertTrue(blocks.any { it is AnswerBlock.Heading && it.text == "Notes" })
        assertTrue(blocks.any { it is AnswerBlock.AnswerList && it.items == listOf("first item") })
        assertTrue(blocks.any { it is AnswerBlock.Table && it.headers == listOf("Name", "Value") })
        assertTrue(blocks.any { it is AnswerBlock.Code && it.text == "const ready = true;" })
        assertTrue(blocks.any { it is AnswerBlock.Equation && it.text == "\$\$E = mc^2\$\$" })
        assertEquals("", safeAnswerHref("javascript:alert(1)"))
        assertEquals("https://docs.python.org/3/", safeAnswerHref("https://docs.python.org/3/"))
    }
}
