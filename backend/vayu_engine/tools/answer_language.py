"""Local education wording for languages the offline answer path supports."""

from __future__ import annotations

SUPPORTED_ANSWER_LANGUAGES = frozenset({"en", "hi", "te"})


def language_supported(language: str) -> bool:
    return language in SUPPORTED_ANSWER_LANGUAGES


def education_outline(language: str, detail: str, prompt: str) -> str:
    if language == "hi":
        if detail == "beginner":
            return f"'{prompt}' के लिए शुरुआती सहायता: पहले इनपुट देखें, फिर एक सरल चरण, फिर जाँच।"
        if detail == "short":
            return f"'{prompt}' के लिए छोटी सहायता: इनपुट बताएँ, नियम लगाएँ, और परिणाम जाँचें।"
        if detail == "detailed":
            return (
                f"'{prompt}' के लिए विस्तृत सहायता: ज्ञात इनपुट लिखें, नियम बताएँ, "
                "एक बीच की जाँच करें, फिर मूल प्रश्न से अंतिम परिणाम मिलाएँ।"
            )
        return f"'{prompt}' को ज्ञात इनपुट, नियम, बीच की जाँच और अंतिम सत्यापन में बाँटें।"
    if language == "te":
        if detail == "beginner":
            return f"'{prompt}' కోసం ప్రారంభ సహాయం: ముందు ఇన్‌పుట్‌లు చూడండి, తర్వాత ఒక సులభ దశ, తర్వాత తనిఖీ."
        if detail == "short":
            return f"'{prompt}' కోసం చిన్న సహాయం: ఇన్‌పుట్‌లు చెప్పండి, నియమం వర్తింపజేయండి, ఫలితం తనిఖీ చేయండి."
        if detail == "detailed":
            return (
                f"'{prompt}' కోసం వివరమైన సహాయం: తెలిసిన ఇన్‌పుట్‌లు రాయండి, నియమం చెప్పండి, "
                "ఒక మధ్య తనిఖీ చేయండి, తర్వాత అసలు ప్రశ్నతో చివరి ఫలితం సరిపోల్చండి."
            )
        return f"'{prompt}' ను తెలిసిన ఇన్‌పుట్‌లు, నియమం, మధ్య తనిఖీ మరియు చివరి ధృవీకరణగా విభజించండి."
    if detail == "beginner":
        return f"Beginner help for '{prompt}': start with the inputs, then one plain step, then a check."
    if detail == "short":
        return f"Short help for '{prompt}': name the inputs, apply the rule, and check the result."
    if detail == "detailed":
        return (
            f"Detailed help for '{prompt}': list the known inputs, name the rule, "
            "work one intermediate check, then verify the final result against the original question."
        )
    return f"Break '{prompt}' into known inputs, formula/rule, intermediate check, and final verification."


def arithmetic_wording(language: str, prompt: str, expression: str, result: str) -> dict[str, str]:
    if language == "hi":
        return {
            "explanation": (
                f"'{prompt}' का शुरुआती हल: {expression} का उपयोग करें। "
                f"बीच का व्यंजक {expression} है। सत्यापित परिणाम {result} है।"
            ),
            "worked_example": f"{expression} की गणना करें और जाँचें कि परिणाम {result} है।",
            "check": f"{expression} की स्वतंत्र गणना {result} के बराबर है।",
            "note": "संख्या वाले चरण स्थानीय कैलकुलेटर से जाँचे गए।",
        }
    if language == "te":
        return {
            "explanation": (
                f"'{prompt}' కు ప్రారంభ పరిష్కారం: {expression} వాడండి। "
                f"మధ్య వ్యక్తీకరణ {expression}. ధృవీకరించిన ఫలితం {result}."
            ),
            "worked_example": f"{expression} లెక్కించి ఫలితం {result} అని తనిఖీ చేయండి.",
            "check": f"{expression} యొక్క స్వతంత్ర లెక్క {result} కు సమానం.",
            "note": "సంఖ్యా దశలు స్థానిక కాలిక్యులేటర్‌తో తనిఖీ చేయబడ్డాయి.",
        }
    return {
        "explanation": (
            f"Beginner solution for '{prompt}': use {expression}. "
            f"The intermediate expression is {expression}. The verified result is {result}."
        ),
        "worked_example": f"Compute {expression} and check that the result is {result}.",
        "check": f"Independent calculation of {expression} equals {result}.",
        "note": "Worked numerical steps were checked with the local calculator.",
    }


def outline_support(language: str) -> dict[str, str]:
    if language == "hi":
        return {
            "worked_example": "इनपुट बताएँ, नियम एक बार लगाएँ, फिर परिणाम जाँचें।",
            "check": "परिणाम की मूल इनपुट से तुलना करें।",
        }
    if language == "te":
        return {
            "worked_example": "ఇన్‌పుట్‌లు చెప్పండి, నియమం ఒకసారి వర్తింపజేయండి, తర్వాత ఫలితం తనిఖీ చేయండి.",
            "check": "ఫలితాన్ని అసలు ఇన్‌పుట్‌లతో పోల్చండి.",
        }
    return {
        "worked_example": "Name the inputs, apply the rule once, then check the result.",
        "check": "Compare the result with the original inputs.",
    }
