from authlib.integrations.flask_client import FlaskOAuth2App
from authlib.oidc.core import CodeIDToken, ImplicitIDToken, UserInfo
from joserfc import jwt
from joserfc.jwk import OctKey
from joserfc.jws import JWSRegistry


class OIDCClient(FlaskOAuth2App):
    def parse_id_token(
        self, token, nonce, claims_options=None, claims_cls=None, leeway=120
    ):
        if "id_token" not in token:
            return None

        metadata = self.load_server_metadata()
        if metadata.get("id_token_signing_alg_values_supported") != ["HS256"]:
            return super().parse_id_token(
                token, nonce, claims_options=claims_options,
                claims_cls=claims_cls, leeway=leeway
            )

        params = {"nonce": nonce, "client_id": self.client_id}
        if claims_cls is None:
            claims_cls = CodeIDToken if "access_token" in token else ImplicitIDToken
        if "access_token" in token:
            params["access_token"] = token["access_token"]
        claims_options = dict(claims_options or {})
        claims_options["iss"] = {"values": [metadata["issuer"]]}
        claims_options["aud"] = {"values": [self.client_id]}

        decoded = jwt.decode(
            token["id_token"],
            key=OctKey.import_key(self.client_secret.encode("utf-8")),
            registry=JWSRegistry(algorithms=["HS256"], strict_check_header=False),
        )
        claims = claims_cls(decoded.claims, decoded.header, claims_options, params)
        claims.validate(leeway=leeway)
        return UserInfo(claims)
