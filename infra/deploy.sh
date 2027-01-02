#!/bin/bash
# アプリを AWS(東京)に公開する。合言葉やキーを変えた後も、これをもう一度実行する。
set -euo pipefail
cd "$(dirname "$0")/.."

export AWS_REGION=ap-northeast-1 AWS_PAGER=""
STACK=coffee-recommender

guests() {
  aws ssm get-parameters-by-path --path /coffee/guests --recursive --with-decryption --output text --query "$1"
}
if [ -z "$(guests 'Parameters[].Name')" ]; then
  echo "合言葉がありません。README の「合言葉を決める」を先に行ってください。" >&2
  exit 1
fi
# 短い合言葉が1つでもあると、アプリは起動しない(entrance.py の SHORTEST_PHRASE)。
short=$(guests 'Parameters[?length(Value) < `16`].Name')
if [ -n "$short" ]; then
  echo "16文字に足りない合言葉があります。長いものに置き直してください: $short" >&2
  exit 1
fi

registry="$(aws sts get-caller-identity --query Account --output text).dkr.ecr.$AWS_REGION.amazonaws.com"
aws ecr describe-repositories --repository-names "$STACK" >/dev/null 2>&1 || {
  aws ecr create-repository --repository-name "$STACK" >/dev/null
  aws ecr put-lifecycle-policy --repository-name "$STACK" --lifecycle-policy-text \
    '{"rules":[{"rulePriority":1,"selection":{"tagStatus":"any","countType":"imageCountMoreThan","countNumber":3},"action":{"type":"expire"}}]}' >/dev/null
}

now=$(date +%Y%m%d-%H%M%S)
image="$registry/$STACK:$now"
aws ecr get-login-password | docker login --username AWS --password-stdin "$registry"
docker build --platform linux/arm64 --provenance=false --tag "$image" .
docker push "$image"

aws cloudformation deploy --stack-name "$STACK" --template-file infra/template.yaml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides "ImageUri=$image" "DeployedAt=$now" "MaxConcurrency=${MAX_CONCURRENCY-20}"
aws cloudformation describe-stacks --stack-name "$STACK" \
  --query 'Stacks[0].Outputs[].[OutputKey,OutputValue]' --output text
