$ErrorActionPreference = 'Stop'
$w = [Windows.Devices.Bluetooth.Advertisement.BluetoothLEAdvertisementWatcher,Windows.Devices.Bluetooth,ContentType=WindowsRuntime]::new()
$w.ScanningMode = 'Passive'
Register-ObjectEvent -InputObject $w -EventName Received -SourceIdentifier smoke | Out-Null
try {
    $w.Start()
    $until = [DateTime]::UtcNow.AddSeconds(20)
    while ([DateTime]::UtcNow -lt $until) {
        if ($w.Status -eq 'Aborted') { throw 'Bluetooth scan aborted. Check the Windows Bluetooth adapter.' }
        $eventItem = Wait-Event -SourceIdentifier smoke -Timeout 1
        if (!$eventItem) { continue }
        $a = $eventItem.SourceEventArgs
        $ad = $a.Advertisement
        @{
            address = [string]$a.BluetoothAddress
            name = $ad.LocalName
            ids = @($ad.ManufacturerData | ForEach-Object { [int]$_.CompanyId })
            services = @($ad.ServiceUuids | ForEach-Object { $_.ToString() })
            rssi = $a.RawSignalStrengthInDBm
        } | ConvertTo-Json -Compress
        Remove-Event -EventIdentifier $eventItem.EventIdentifier
    }
} finally {
    $w.Stop()
    Unregister-Event -SourceIdentifier smoke
}
