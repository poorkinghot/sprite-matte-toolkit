param(
    [Parameter(Mandatory = $true)]
    [string]$InputVideo,
    [Parameter(Mandatory = $true)]
    [string]$OutputFile,
    [ValidateRange(0, 10)]
    [int]$VideoQuality = 9,
    [ValidateRange(0, 10)]
    [int]$AudioQuality = 6,
    [string]$PixelFormat = "yuv420p"
)

if (-not (Test-Path -LiteralPath $InputVideo)) {
    Write-Error "Input video not found: $InputVideo"
    exit 1
}

$outParent = Split-Path -Parent $OutputFile
if ($outParent) {
    New-Item -ItemType Directory -Force -Path $outParent | Out-Null
}

& ffmpeg -y -i $InputVideo -c:v libtheora -q:v $VideoQuality -c:a libvorbis -q:a $AudioQuality -pix_fmt $PixelFormat $OutputFile
exit $LASTEXITCODE
