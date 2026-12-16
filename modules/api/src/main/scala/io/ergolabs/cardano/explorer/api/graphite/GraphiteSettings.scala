package io.ergolabs.cardano.explorer.api.graphite

import derevo.derive
import tofu.logging.derivation.loggable

@derive(loggable)
final case class GraphiteSettings(
  host: String,
  port: Int,
)
