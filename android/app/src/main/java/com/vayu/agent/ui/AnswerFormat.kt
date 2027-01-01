package com.vayu.agent.ui

sealed class AnswerBlock {
    data class Prose(val text: String) : AnswerBlock()
    data class Heading(val text: String) : AnswerBlock()
    data class AnswerList(val ordered: Boolean, val items: List<String>) : AnswerBlock()
    data class Code(val text: String) : AnswerBlock()
    data class Table(val headers: List<String>, val rows: List<List<String>>) : AnswerBlock()
    data class Equation(val text: String) : AnswerBlock()
}

fun formatAnswer(source: String): List<AnswerBlock> {
    return try {
        parseAnswer(source).ifEmpty { listOf(AnswerBlock.Prose(source)) }
    } catch (_: Exception) {
        listOf(AnswerBlock.Prose(source))
    }
}

private fun splitRow(line: String): List<String> =
    line.trim().removePrefix("|").removeSuffix("|").split("|").map { it.trim() }

private fun isSeparator(line: String): Boolean =
    Regex("""^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$""").matches(line)

private fun parseAnswer(source: String): List<AnswerBlock> {
    val lines = source.replace("\r\n", "\n").split("\n")
    val blocks = mutableListOf<AnswerBlock>()
    val prose = mutableListOf<String>()
    var index = 0
    fun flush() {
        val text = prose.joinToString("\n").trim()
        prose.clear()
        if (text.isNotEmpty()) blocks.add(AnswerBlock.Prose(text))
    }
    while (index < lines.size) {
        val line = lines[index]
        if (line.trim().startsWith("```")) {
            flush()
            index += 1
            val code = mutableListOf<String>()
            while (index < lines.size && !lines[index].trim().startsWith("```")) {
                code.add(lines[index])
                index += 1
            }
            if (index < lines.size) index += 1
            blocks.add(AnswerBlock.Code(code.joinToString("\n")))
            continue
        }
        val heading = Regex("""^(#{1,3})\s+(.+)$""").find(line)
        if (heading != null) {
            flush()
            blocks.add(AnswerBlock.Heading(heading.groupValues[2].trim()))
            index += 1
            continue
        }
        if (Regex("""^(\$\$.+\$\$|\$[^$]+\$)$""").matches(line.trim())) {
            flush()
            blocks.add(AnswerBlock.Equation(line.trim()))
            index += 1
            continue
        }
        if (line.contains("|") && index + 1 < lines.size && isSeparator(lines[index + 1])) {
            flush()
            val headers = splitRow(line)
            index += 2
            val rows = mutableListOf<List<String>>()
            while (index < lines.size && lines[index].contains("|") && lines[index].isNotBlank()) {
                rows.add(splitRow(lines[index]))
                index += 1
            }
            blocks.add(AnswerBlock.Table(headers, rows))
            continue
        }
        val unordered = Regex("""^[-*]\s+(.+)$""").find(line)
        val ordered = Regex("""^\d+\.\s+(.+)$""").find(line)
        if (unordered != null || ordered != null) {
            flush()
            val listOrdered = ordered != null
            val items = mutableListOf<String>()
            while (index < lines.size) {
                val item = if (listOrdered) Regex("""^\d+\.\s+(.+)$""").find(lines[index]) else Regex("""^[-*]\s+(.+)$""").find(lines[index])
                if (item == null) break
                items.add(item.groupValues[1])
                index += 1
            }
            blocks.add(AnswerBlock.AnswerList(listOrdered, items))
            continue
        }
        if (line.isBlank()) {
            flush()
            index += 1
            continue
        }
        prose.add(line)
        index += 1
    }
    flush()
    return blocks
}

fun safeAnswerHref(url: String): String {
    return try {
        val parsed = java.net.URI(url)
        if (parsed.scheme != "https" || parsed.userInfo != null) "" else url
    } catch (_: Exception) {
        ""
    }
}
