package io.ergolabs.cardano.explorer.api.configs

import derevo.derive
import tofu.logging.derivation.loggable

@derive(loggable)
final case class RequestConfig(maxLimitTransactions: Int, maxLimitOutputs: Int)
