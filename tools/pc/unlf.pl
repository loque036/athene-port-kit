# undo adb 1.0.32 LF -> CRLF translation, chunk-safe
binmode STDIN; binmode STDOUT;
my ($cr, $lf) = (chr(13), chr(10));
my $hold = "";
while (read(STDIN, my $buf, 1048576)) {
  $buf = $hold . $buf; $hold = "";
  if (substr($buf, -1) eq $cr) { $hold = $cr; chop $buf; }
  $buf =~ s/$cr$lf/$lf/g;
  print $buf;
}
print $hold;
