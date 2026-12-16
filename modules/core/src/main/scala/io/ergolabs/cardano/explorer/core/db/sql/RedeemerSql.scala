package io.ergolabs.cardano.explorer.core.db.sql

import cats.data.NonEmptyList
import doobie._
import doobie.syntax.all._
import io.ergolabs.cardano.explorer.core.db.instances._
import io.ergolabs.cardano.explorer.core.db.models.Redeemer

final class RedeemerSql(implicit lh: LogHandler) {

  private val select =
    fr"""
         |select
         |  r.id,
         |  r.tx_id,
         |  r.unit_mem,
         |  r.unit_steps,
         |  r.fee,
         |  r.purpose,
         |  r.index,
         |  encode(r.script_hash, 'hex'),
         |  rd.value::text,
         |  encode(rd.bytes, 'hex')
         |from redeemer r
         |left join redeemer_data rd on rd.id = r.redeemer_data_id
         |""".stripMargin

  def getByTxId(txId: Long): Query0[Redeemer] =
    (select ++ fr"where r.tx_id = $txId").query

  def getByTxIds(txIds: NonEmptyList[Long]): Query0[Redeemer] =
    (select ++ Fragments.in(fr"where r.tx_id", txIds)).query

  def getByIds(ids: NonEmptyList[Long]): Query0[Redeemer] =
    (select ++ Fragments.in(fr"where r.id", ids)).query
}
