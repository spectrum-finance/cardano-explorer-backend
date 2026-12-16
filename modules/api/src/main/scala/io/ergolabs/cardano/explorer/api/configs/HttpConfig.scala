package io.ergolabs.cardano.explorer.api.configs

import derevo.derive
import tofu.logging.derivation.loggable

@derive(loggable)
final case class HttpConfig(host: String, port: Int, pathPrefix: Option[String] = None)
