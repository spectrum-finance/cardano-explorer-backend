package io.ergolabs.cardano.explorer.api.configs

import cats.effect.{Blocker, ContextShift, Sync}
import pureconfig.{ConfigReader, ConfigSource}

import scala.reflect.ClassTag

trait ConfigBundleCompanion[T] {

  def load[F[_]: Sync: ContextShift](pathOpt: Option[String], blocker: Blocker)(implicit
    r: ConfigReader[T],
    ct: ClassTag[T]
  ): F[T] =
    blocker.blockOn(Sync[F].delay {
      pathOpt.map(ConfigSource.file).getOrElse(ConfigSource.default).loadOrThrow[T]
    })
}
