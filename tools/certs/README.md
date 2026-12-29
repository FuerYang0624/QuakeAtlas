这里仅有中国地震局地球物理研究所官网证书列出的**公开中间证书** XinNet DV TLS RSA CA 2025。部分服务节点没有送齐证书链。来源为该站点证书的颁发机构信息 [CA Issuers](http://ica.oem.trustca.net/XinNetDVTLSRSACA2025.crt)。可用系统根证书验证其签发机构 TrustAsia TLS RSA Root CA。仓库不分发根证书或私钥。

仅向 www.cea-igp.ac.cn 发起请求时加载，检查 DER 摘要并要求验证至运行环境中已受信任的根。主机名、证书链和有效期检查保持开启。若校验失败则报告来源不可用，不切换到明文连接。

当站点改用完整证书链时即可移除此文件与对应的 issuer_context 分支。
