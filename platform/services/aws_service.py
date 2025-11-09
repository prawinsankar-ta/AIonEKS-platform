"""
AWS Service Integration
"""
import boto3
from typing import List, Dict, Any, Optional
from botocore.exceptions import ClientError, BotoCoreError
from config import settings


class AWSService:
    """AWS service integration wrapper"""
    
    def __init__(self, credentials: Dict[str, str] = None, region: str = None):
        self.region = region or settings.aws_region
        self.credentials = credentials
        self._session = None
    
    def get_session(self):
        """Get boto3 session"""
        if self._session is None:
            if self.credentials:
                self._session = boto3.Session(
                    aws_access_key_id=self.credentials.get("access_key_id"),
                    aws_secret_access_key=self.credentials.get("secret_access_key"),
                    aws_session_token=self.credentials.get("session_token"),
                    region_name=self.region
                )
            else:
                self._session = boto3.Session(region_name=self.region)
        return self._session
    
    def get_available_regions(self) -> List[str]:
        """Get list of available AWS regions"""
        try:
            ec2 = self.get_session().client("ec2")
            response = ec2.describe_regions()
            return [region["RegionName"] for region in response["Regions"]]
        except Exception as e:
            # Fallback to common regions
            return [
                "us-east-1", "us-east-2", "us-west-1", "us-west-2",
                "eu-west-1", "eu-west-2", "eu-central-1",
                "ap-southeast-1", "ap-southeast-2", "ap-northeast-1"
            ]
    
    def get_availability_zones(self, region: str = None) -> List[str]:
        """Get list of availability zones for a region"""
        try:
            ec2 = self.get_session().client("ec2", region_name=region or self.region)
            response = ec2.describe_availability_zones(
                Filters=[{"Name": "state", "Values": ["available"]}]
            )
            return [az["ZoneName"] for az in response["AvailabilityZones"]]
        except Exception as e:
            return []
    
    def get_instance_types(self, instance_family: str = None) -> List[str]:
        """Get list of available instance types"""
        try:
            ec2 = self.get_session().client("ec2")
            filters = []
            if instance_family:
                filters.append({"Name": "instance-type", "Values": [f"{instance_family}.*"]})
            
            response = ec2.describe_instance_type_offerings(
                LocationType="region",
                Filters=filters
            )
            
            instance_types = [
                offering["InstanceType"]
                for offering in response["InstanceTypeOfferings"]
            ]
            return sorted(set(instance_types))
        except Exception as e:
            # Fallback to common instance types
            return [
                "g5.xlarge", "g5.xlarge", "g5.2xlarge", "g5.4xlarge",
                "inf2.xlarge", "inf2.24xlarge", "inf2.48xlarge",
                "trn1.2xlarge", "trn1.32xlarge"
            ]
    
    def get_eks_cluster_versions(self) -> List[str]:
        """Get list of available EKS cluster versions"""
        try:
            eks = self.get_session().client("eks")
            response = eks.describe_addon_versions()
            # Extract unique versions from addon versions
            versions = set()
            for addon in response.get("addons", []):
                for version_info in addon.get("addonVersions", []):
                    compat_versions = version_info.get("compatibilities", [])
                    for compat in compat_versions:
                        cluster_version = compat.get("clusterVersion")
                        if cluster_version:
                            versions.add(cluster_version)
            
            # Sort versions (newest first)
            return sorted(versions, reverse=True)[:5]  # Return top 5
        except Exception as e:
            # Fallback to recent versions
            return ["1.33", "1.32", "1.31", "1.30", "1.29"]
    
    def validate_credentials(self) -> Dict[str, Any]:
        """Validate AWS credentials"""
        try:
            sts = self.get_session().client("sts")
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
    
    def check_service_quotas(self, service_code: str, quota_codes: List[str]) -> Dict[str, Any]:
        """Check AWS service quotas"""
        try:
            service_quotas = self.get_session().client("service-quotas")
            results = {}
            
            for quota_code in quota_codes:
                try:
                    response = service_quotas.get_service_quota(
                        ServiceCode=service_code,
                        QuotaCode=quota_code
                    )
                    quota = response["Quota"]
                    results[quota_code] = {
                        "quota_name": quota.get("QuotaName"),
                        "value": quota.get("Value"),
                        "adjustable": quota.get("Adjustable")
                    }
                except Exception as e:
                    results[quota_code] = {"error": str(e)}
            
            return results
        except Exception as e:
            return {"error": str(e)}

