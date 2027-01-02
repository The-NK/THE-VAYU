package com.vayu.agent.domain.recovery

/**
 * Pairing-link restore after activity recreation or process death.
 * A live paired session keeps its engine; an unpaired phone may still
 * confirm the VIEW intent that launched it.
 */
object PairingRestorePolicy {
    fun shouldOfferLaunchLink(paired: Boolean, viewAction: Boolean, data: String?): Boolean =
        !paired && viewAction && !data.isNullOrBlank()
}
