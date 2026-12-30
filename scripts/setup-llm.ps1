$ErrorActionPreference='Stop'
Set-Location -LiteralPath "$PSScriptRoot\.."
foreach($dir in 'models','runtime/tools'){if(!(Test-Path $dir)){New-Item -ItemType Directory $dir | Out-Null}}
function Get-VerifiedArtifact($url,$path,$sha){
 if(!(Test-Path -LiteralPath $path)){
 if(Test-Path -LiteralPath "$path.partial"){throw 'Check existing partial download before retrying'}
 curl.exe --fail --silent --show-error --location --proto '=https' --retry 2 --output "$path.partial" $url
 if($LASTEXITCODE){throw "Download failed"}
 if((Get-FileHash -LiteralPath "$path.partial").Hash -ne $sha){throw 'Checksum mismatch'}
 Move-Item -LiteralPath "$path.partial" -Destination $path
 }
 if((Get-FileHash -LiteralPath $path).Hash -ne $sha){throw 'Unexpected file'}
 Write-Output "Verified $path"
}
Get-VerifiedArtifact 'https://github.com/ggml-org/llama.cpp/releases/download/b13833/llama-b13833-bin-win-cpu-x64.zip' 'runtime/tools/llama-b13833.zip' 'b86e7b5691e792a8ea4686eb2039edab8cb44b50ae84700313e3fd9f7242becf'
if(!(Test-Path runtime/tools/llama-b13833)){Expand-Archive -LiteralPath runtime/tools/llama-b13833.zip -DestinationPath runtime/tools/llama-b13833}
Get-VerifiedArtifact 'https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf' 'models/Qwen3-1.7B-Q8_0.gguf' '061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a'
