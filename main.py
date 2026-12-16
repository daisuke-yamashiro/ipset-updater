#! /usr/bin/env python3
import json
from os import environ
from logging import getLogger, DEBUG, INFO, StreamHandler, Formatter
from urllib.request import urlopen, Request
from urllib.error import URLError
from ip_set import IPSet, IPSets, get_client
from parsers import get_parser, get_key


BUCKET_NAME = environ.get('BUCKET_NAME')
URL_LIST_FILE_KEY = environ.get('URL_LIST_FILE_KEY', 'urls.json')
PROFILE = environ.get('AWS_PROFILE')
REGION = environ.get('AWS_REGION')


# S3から指定したファイルを取得する
def get_file_from_s3(bucket_name: str, file_key: str):
    client = get_client(region=REGION, profile=PROFILE, service='s3')
    try:
        response = client.get_object(Bucket=bucket_name, Key=file_key)
        logger.info(f"S3からファイルを取得しました: s3://{bucket_name}/{file_key}")
        return response.get('Body').read().decode('utf-8')
    except Exception as e:
        logger.error(f"S3からファイルを取得に失敗しました: {file_key}: {e}")
        return None

# 指定されたURLからIPアドレスのリストを取得する


def get_ip_prefixes(url: str, parser: str=False):
    if parser:
        parser = get_parser(parser)
        key = get_key(parser)
    else:
        parser = None
        key = None
    logger.info(f"IPアドレスの一覧を取得します: {url}")
    request = Request(
        url, headers={"User-Agent": "curl/8.7.1", "Accept": "*/*"})
    try:
        logger.info(f"URL: {url} からIPアドレスの一覧を取得します")
        with urlopen(request) as response:
            logger.info(f"URL: {url} からIPアドレスの一覧を取得しました parser={parser}")
            prefixes = json.loads(response.read().decode(
                'utf-8')).get(key, [])
            logger.info(f"IPアドレスの一覧を取得しました: {prefixes}")
            if parser:
                prefixes = parser(prefixes)
            return prefixes
    except URLError as e:
        logger.error(f"IPアドレスの一覧の取得に失敗しました: {url}: {e}")
        return None


def update_ip_set(ip_set: IPSet, prefixes: list[str]):
    try:
        diff = ip_set.diff(new_addresses=prefixes)
        add = diff.get('add')
        delete = diff.get('delete')
        if add:
            logger.info(f"IPセット {ip_set.name}に追加するIPアドレス: {add}")
        if delete:
            logger.info(f"IPセット {ip_set.name}から削除するIPアドレス: {delete}")
        if not add and not delete:
            logger.info(f"IPセット {ip_set.name}の更新は不要です")
            return None
        update = ip_set.update(new_addresses=prefixes)
        logger.info(f"IPセット {ip_set.name}の更新に成功しました")
        return update
    except Exception as e:
        logger.error(f"IPセット {ip_set.name}の更新に失敗しました: {e}")
        return None


def main():
    if IS_LOCAL:
        logger.info("ローカルモードで実行します")
        with open('./urls.json', 'r') as f:
            urls = json.load(f)
    else:
        urls = get_file_from_s3(BUCKET_NAME, URL_LIST_FILE_KEY)
        if not urls:
            logger.error(
                f"URLリストの取得に失敗しました: s3://{BUCKET_NAME}/{URL_LIST_FILE_KEY}")
            return
        urls = json.loads(urls)
    ip_sets = IPSets()
    if not urls:
        logger.error(f"URLリストの取得に失敗しました:")
        return
    for name, url in urls.items():
        prefixes = []
        if isinstance(url, list):
            print(url)
            for item in url:
                print(f"item={item}")
                logger.info(f"URL: {item.get('url')} parser={item.get('parser')}")
                prefixes.extend(get_ip_prefixes(item.get('url'), item.get('parser')))
            continue
        logger.info(f"IPアドレスの一覧を取得しました: {prefixes}")
        ip_set = ip_sets.get(name=name, as_dict=False)
        if not ip_set:
            logger.error(f"IPセット {name}が見つかりませんでした")
            continue

    # for name, url in urls.items():
    #     # URL部分がリストの場合は複数のURLからIPアドレスの一覧を取得する
    #     if isinstance(url, list):
    #         logger.info(f" IPセット {name} はリストです")
    #         for url in url:
    #             logger.info(f"URL: {url.get('url')}")
    #         continue

        ip_set = ip_sets.get(name=name, as_dict=False)
        if not ip_set:
            logger.error(f"IPセット {name}が見つかりませんでした")
            continue
        prefixes = get_ip_prefixes(url)
        if prefixes:
            logger.info(f"IPアドレスの一覧を取得しました: {name}")
            update_ip_set(ip_set, prefixes)
        else:
            logger.error(f"IPアドレスの一覧の取得に失敗しました: {name}")


if __name__ == "__main__":
    IS_LOCAL = True
    logger = getLogger(__name__)
    logger.setLevel(DEBUG)
    handler = StreamHandler()
    handler.setFormatter(
        Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(handler)
    main()
