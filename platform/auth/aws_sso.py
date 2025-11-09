"""
AWS SSO/SAML Authentication
"""
import boto3
from typing import Optional, Dict, Any
from botocore.exceptions import ClientError, BotoCoreError
from config import settings


class AWSSSOAuth:
    """AWS SSO Authentication handler"""
    
    def __init__(self, region: str = None):
        self.region = region or settings.aws_region
        self.sso_client = None
    
    def get_sso_client(self, credentials: Dict[str, str] = None):
        """Get SSO client with optional credentials"""
        if credentials:
            session = boto3.Session(
                aws_access_key_id=credentials.get("access_key_id"),
                aws_secret_access_key=credentials.get("secret_access_key"),
                aws_session_token=credentials.get("session_token"),
                region_name=self.region
            )
            return session.client("sso")
        else:
            return boto3.client("sso", region_name=self.region)
    
    def validate_credentials(self, credentials: Dict[str, str]) -> Dict[str, Any]:
        """Validate AWS credentials"""
        try:
            session = boto3.Session(
                aws_access_key_id=credentials.get("access_key_id"),
                aws_secret_access_key=credentials.get("secret_access_key"),
                aws_session_token=credentials.get("session_token"),
                region_name=self.region
            )
            
            sts = session.client("sts")
            identity = sts.get_caller_identity()
            
            return {
                "valid": True,
                "account_id": identity.get("Account"),
                "user_arn": identity.get("Arn"),
                "user_id": identity.get("UserId")
            }
        except (ClientError, BotoCoreError) as e:
            return {
                "valid": False,
                "error": str(e)
            }
    
    def assume_role(self, role_arn: str, session_name: str, credentials: Dict[str, str] = None) -> Optional[Dict[str, str]]:
        """Assume an IAM role"""
        try:
            if credentials:
                session = boto3.Session(
                    aws_access_key_id=credentials.get("access_key_id"),
                    aws_secret_access_key=credentials.get("secret_access_key"),
                    aws_session_token=credentials.get("session_token"),
                    region_name=self.region
                )
            else:
                session = boto3.Session(region_name=self.region)
            
            sts = session.client("sts")
            response = sts.assume_role(
                RoleArn=role_arn,
                RoleSessionName=session_name
            )
            
            creds = response["Credentials"]
            return {
                "access_key_id": creds["AccessKeyId"],
                "secret_access_key": creds["SecretAccessKey"],
                "session_token": creds["SessionToken"],
                "expiration": creds["Expiration"].isoformat()
            }
        except (ClientError, BotoCoreError) as e:
            return None
    
    def get_sso_login_url(self, start_url: str) -> Optional[str]:
        """Get SSO login URL (for browser-based SSO)"""
        try:
            sso = self.get_sso_client()
            # Note: AWS SSO login is typically handled via browser
            # This is a placeholder for the SSO flow
            return start_url
        except Exception as e:
            return None

