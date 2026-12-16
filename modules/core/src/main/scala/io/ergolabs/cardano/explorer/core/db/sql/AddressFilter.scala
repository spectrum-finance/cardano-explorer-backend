package io.ergolabs.cardano.explorer.core.db.sql

import doobie._
import doobie.syntax.all._
import io.ergolabs.cardano.explorer.core.types.Addr

private[sql] object AddressFilter {
  private val alphabet = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

  // The snapshot indexes payment_cred, but not address. Decode just the first
  // 29 bytes of a mainnet Shelley address (header and 28-byte credential).
  // This is an index hint only: the complete address must always match too.
  private def credential(addr: String): Option[String] = {
    if (!addr.startsWith("addr1") || addr.length < 58) return None
    val groups = addr.substring(5, 52).map(ch => alphabet.indexOf(ch))
    if (groups.exists(_ < 0)) return None
    val data = groups.foldLeft(BigInt(0))((bits, n) => (bits << 5) + n) >> 3
    val header = (data >> 224).toInt
    if (header >= 128 || (header & 15) != 1) return None
    val hex = data.toString(16)
    Some(hex.takeRight(56))
  }

  def apply(addr: Addr): Fragment = credential(addr.value) match {
    case Some(cred) => fr"o.payment_cred = decode($cred, 'hex') and o.address = $addr"
    case None       => fr"o.address = $addr"
  }
}
