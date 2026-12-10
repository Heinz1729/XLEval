param([string]$File,[int]$Case)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
function Reply($x){[Console]::WriteLine((ConvertTo-Json -InputObject $x -Depth 6 -Compress));[Console]::Out.Flush()}
$xl=$null;$wb=$null;$held=$false
$lock=[Threading.Mutex]::new($false,'Local\XLEval85TimedExcel')
try{
 try{$held=$lock.WaitOne(120000)}catch [Threading.AbandonedMutexException]{$held=$true}
 if(-not $held){throw 'Timing lock unavailable'}
 $xl=New-Object -ComObject Excel.Application
 $xl.Visible=$false;$xl.DisplayAlerts=$false;$xl.ScreenUpdating=$false;$xl.EnableEvents=$false
 $xl.AutomationSecurity=3;$xl.AskToUpdateLinks=$false
 $boot=$xl.Workbooks.Add();$xl.Calculation=-4135;$xl.MultiThreadedCalculation.Enabled=$false
 Reply @{status='ready';excel=([string]$xl.Version+' build '+$xl.Build);singleThread=(-not $xl.MultiThreadedCalculation.Enabled)}
 while($null -ne ($line=[Console]::ReadLine())){
  $msg=$line | ConvertFrom-Json
  if($msg.op -eq 'quit'){break}
  if($msg.op -eq 'reset'){
   if($null -ne $wb){$wb.Close($false);$wb=$null}
   $wb=$xl.Workbooks.Open($File,0,$true)
   $ws=$wb.Worksheets.Item('Policy')
   $width=if($Case -eq 2){12}else{22}
   $n=if($Case -eq 2){1}else{4}
   [void]$ws.Range('A6').Resize(24,$width).ClearContents()
   $xl.CalculateFullRebuild()
   Reply @{status='reset'};continue
  }
  if($msg.op -ne 'step'){throw 'Unexpected protocol message'}
  $r=[int]$msg.row[0]+5
  $v=New-Object 'object[,]' 1,$width
  for($j=0;$j -lt $width;$j++){$v[0,$j]=[double]$msg.row[$j]}
  $ws.Range("A$r").Resize(1,$width).Value2=$v
  $watch=[Diagnostics.Stopwatch]::StartNew();$xl.Calculate();$watch.Stop();$ms=$watch.Elapsed.TotalMilliseconds
  $read={
   $result=@();$valid=$true
   for($j=1;$j -le $n;$j++){
    $c=$ws.Cells.Item($r,($width+$j))
    $f=[bool]$c.HasFormula
    if(-not $f){try{$f=[bool]$c.HasSpill}catch{}}
    $a=$c.Value2
    if(-not $f -or $a -isnot [double]){$valid=$false;$result+=$null}else{$result+=[double]$a}
   }
   return @{action=$result;formula=$valid}
  }
  $answer=& $read
  $full=@();$stable=$true
  if($r -eq 29){
   foreach($i in 1..3){
    $watch.Restart();$xl.CalculateFullRebuild();$watch.Stop()
    $full+=$watch.Elapsed.TotalMilliseconds
    $check=& $read
    if(($check|ConvertTo-Json -Compress) -ne ($answer|ConvertTo-Json -Compress)){$stable=$false}
   }
  }
  Reply @{status='step';action=$answer.action;formula=$answer.formula;inc=$ms;full=$full;stable=$stable}
 }
}catch{Reply @{error=($_.Exception.Message+' at line '+$_.InvocationInfo.ScriptLineNumber)};exit 1}
finally{
 if($null -ne $wb){try{$wb.Close($false)}catch{}}
 if($null -ne $xl){try{$xl.Quit()}catch{}}
 if($held){$lock.ReleaseMutex()};$lock.Dispose()
}
