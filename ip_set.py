# IPセット操作用ヘルパークラス
from boto3 import client, Session
from typing import Dict, List, Any

# WAFv2クライアントを取得


def get_client(region: str, profile: str = None, service: str = 'wafv2') -> client:
    if (profile is not None and profile != ''):
        session = Session(profile_name=profile)
        return session.client(service, region_name=region)
    else:
        return client(service, region_name=region)


# IPセット操作用クラス
class IPSet:
    def __init__(self, id: str, name: str, scope: str = "REGIONAL", region: str = "ap-northeast-1", profile: str = None):
        self.id = id
        self.name = name
        self.scope = scope
        self.region = region
        self.client = get_client(region, profile)
        self.ip_set = self.get_ip_set()
        self.addresses = self.ip_set.get('IPSet').get('Addresses')
        self.lock_token = self.ip_set.get('LockToken')

    def get(self):
        return self.ip_set

    def get_addresses(self):
        return self.addresses

    def get_lock_token(self):
        return self.lock_token

    def get_ip_set(self):
        return self.client.get_ip_set(
            Scope=self.scope,
            Id=self.id,
            Name=self.name
        )

    # 新しいIPアドレスと現在のIPアドレスの差分を返す
    def diff(self, new_addresses: list[str]):
        add = []
        delete = []
        for address in new_addresses:
            if address not in self.addresses:
                add.append(address)
        for address in self.addresses:
            if address not in new_addresses:
                delete.append(address)
        return {'add': add, 'delete': delete}

    # IPセットを更新する
    def update(self, new_addresses: list[str]):
        try:
            return self.client.update_ip_set(
                Scope=self.scope,
                Id=self.id,
                Name=self.name,
                Addresses=new_addresses,
                LockToken=self.lock_token
            )
        except Exception as e:
            raise e


# IPセットリスト操作用クラス
# いったん指定したリージョンのIPセットを取得して保存する。
class IPSets:
    def __init__(self, scope: str = "REGIONAL", region: str = "ap-northeast-1"):
        self.scope = scope
        self.region = region
        self.client = get_client(region)
        self.ip_set_list = self.get_ip_set_list()

    # 指定したリージョンのIPセット一覧を取得して辞書として保存する。
    # リストとして返す場合はgetメソッドを使用する。

    def get_ip_set_list(self):
        ip_sets = []
        NextMarker = ''
        while True:
            params = {'Scope': self.scope}
            if NextMarker:
                params['NextMarker'] = NextMarker
            response = self.client.list_ip_sets(**params)
            ip_sets.extend(response.get('IPSets', []))
            NextMarker = response.get('NextMarker') or ''
            if not NextMarker:
                break
        return ip_sets

    # 保存しているIPセットを辞書かIPSetオブジェクトで返す
    # name: IPセット名
    # 省略時は全てのIPセット全体のリストを返す
    # as_dict: Trueの場合は辞書、Falseの場合はIPSetオブジェクトで返す
    # 省略時は辞書で返す
    def get(self, name: str = False, as_dict: bool = True):
        if name:
            target = next(
                (ip_set for ip_set in self.ip_set_list
                 if ip_set.get('Name') == name), None)
            if not as_dict:
                target = IPSet(
                    name=target['Name'],
                    id=target['Id']
                )
            return target
        else:
            if not as_dict:
                return [IPSet(
                    name=ip_set.get('Name'),
                    id=ip_set.get('Id')
                ) for ip_set in self.ip_set_list]
            else:
                return self.ip_set_list
