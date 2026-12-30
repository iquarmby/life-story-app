# Synthetic calibration sentences only. Keep audio in memory.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice.SelectVoice('Microsoft Hazel Desktop')
    foreach ($sentence in 'The red train arrives at the station.', 'A small boat crosses the river.') {
        $stream = New-Object System.IO.MemoryStream
        try {
            $voice.SetOutputToWaveStream($stream)
            $voice.Speak($sentence)
            $voice.SetOutputToNull()
            [Convert]::ToBase64String($stream.ToArray())
        } finally { $stream.Dispose() }
    }
} finally { $voice.Dispose() }
