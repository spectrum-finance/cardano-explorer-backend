package io.ergolabs.cardano.explorer.core.db.models

import io.circe.Json
import io.ergolabs.cardano.explorer.core.ScriptPurpose
import io.ergolabs.cardano.explorer.core.types.{Bytea, Hash28}

final case class Redeemer(
  id: Long,
  txId: Long,
  unitMem: Long,
  unitSteps: Long,
  fee: Option[BigInt],
  purpose: ScriptPurpose,
  index: Int,
  scriptHash: Option[Hash28],
  data: Option[Json],
  dataBin: Option[Bytea]
)
