from __future__ import annotations

import random
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from . import app_supply
from .const import DOMAIN
from .data_client import StateGridDataClient
from .utils.logger import LOGGER


class StateGridCoordinator(DataUpdateCoordinator):
    def __init__(self, hass: HomeAssistant) -> None:
        self._manual_force = False
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=self._idle_interval(),
        )
        self.data_client: StateGridDataClient = hass.data[DOMAIN]

    @staticmethod
    def _idle_interval() -> timedelta:
        """12 小时多一点随机（12小时06分~13小时30分），避开固定整点。"""
        return timedelta(minutes=random.randint(12 * 60 + 6, 13 * 60 + 30))

    async def async_manual_refresh(self) -> None:
        """手动刷新：强制跳过内部 12 小时闸门拉取一次。"""
        self._manual_force = True
        self.update_interval = self._idle_interval()
        await self.async_refresh()

    async def _async_update_data(self):
        # 智能判断是否需要强制刷新：
        # - 首次安装（powerUserList 为空）：必须强制刷新，否则永远拉不到数据
        # - sidecar 刚推来一批浏览器抓的响应：必须刷新一次，不然这批数据没人消费就过期了
        # - 手动刷新：强制跳过内部 12 小时闸门
        # - 重启场景（有缓存数据）：不强制刷新，由 refresh_data 内部 12 小时判断决定
        #   这样可以避免重启就触发 API 调用，消耗 RK001 日额度
        try:
            await app_supply.async_fill_cache(self.hass, self.data_client)
        except Exception as exc:
            LOGGER.warning("App 通道本轮不可用：%s %s", type(exc).__name__, str(exc)[:120])
        has_cached_data = bool(self.data_client.powerUserList)
        push_pending = bool(getattr(self.data_client, "push_pending", False))
        manual_force = self._manual_force
        self._manual_force = False
        force_refresh = not has_cached_data or push_pending or manual_force
        await self.data_client.refresh_data(force_refresh=force_refresh)
        return self.data_client.get_door_account()
