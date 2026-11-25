#!/usr/bin/env perl
use strict;
use warnings;

use B ();
use Config ();
use Cwd qw(abs_path);
use Digest::SHA qw(sha256_hex);
use Fcntl qw(O_WRONLY O_CREAT O_EXCL);
use FindBin;
use lib "$FindBin::Bin/lib";
use HTTP::Request::Common qw(GET);
use JSON::PP ();
use ObservedPlack;
use Plack ();
use Plack::Test ();
use Time::HiRes qw(time);

my ($mode, $output) = @ARGV;
die "Usage: observe.pl baseline|workaround output.json\n" unless @ARGV == 2;
my $started = int(time() * 1_000_000) * 1000;
my $instance = 'plack-' . unpack('H*', Crypt::SysRandom::random_bytes(16));
my (@generated, @requests);
my ($app, $state) = ObservedPlack::application($mode, sub { push @generated, $_[0] });
# MockHTTP exercises real PSGI middleware and HTTP request/response objects in
# this process. It does not bind a socket or run an external HTTP server.
my $client = Plack::Test->create($app, backend => 'MockHTTP');
for my $session (1 .. 3) {
    my $cookie;
    for my $visit (1 .. 2) {
        my $request = GET('http://localhost/session');
        $request->header('Cookie' => $cookie) if defined $cookie;
        my $response = $client->request($request);
        die "Session request failed\n" unless $response->code == 200;
        my $body = JSON::PP->new->decode($response->content);
        die "Session continuity failed\n" unless $body->{visits} == $visit;
        my @cookies = $response->header('Set-Cookie');
        die "Expected one session cookie\n" unless @cookies == 1;
        my ($sid) = $cookies[0] =~ /\Aplack_session=([0-9a-f]{40});/;
        die "Invalid session identifier\n" unless defined($sid) && $state->validate_session_id($sid);
        my $next_cookie = "plack_session=$sid";
        die "Unexpected session rotation\n" if defined($cookie) && $cookie ne $next_cookie;
        $cookie = $next_cookie;
        push @requests, {
            session => $session, visit => $visit, status => $response->code,
            sid_sha256 => sha256_hex($sid), observed_time_unix_nano => int(time()*1_000_000)*1000,
        };
    }
}

sub file_identity {
    my ($path) = @_;
    my $absolute = abs_path($path) or die "Missing loaded module: $path\n";
    open my $fh, '<:raw', $absolute or die "$absolute: $!";
    my $hash = Digest::SHA->new(256)->addfile($fh)->hexdigest;
    return {path => $absolute, sha256 => $hash, size_bytes => -s $absolute};
}

my @modules;
for my $module (sort keys %INC) {
    next unless defined($INC{$module}) && !ref($INC{$module}) && -f $INC{$module};
    push @modules, {module => $module, %{file_identity($INC{$module})}};
}
my $entropy_name = B::svref_2object(\&Crypt::SysRandom::random_bytes)->GV->NAME;
my $entropy_sample = Crypt::SysRandom::random_bytes(20);
die "Entropy read failed\n" unless length($entropy_sample) == 20;
open my $device, '<:raw', '/dev/urandom' or die "Cannot open system entropy: $!";
my $is_character_device = -c $device;
my $device_read = sysread($device, my $device_sample, 20);
die "System entropy probe failed\n"
    unless $is_character_device && defined($device_read) && $device_read == 20;
close $device;
my $report = {
    contract => 'observed-plack-workload-v1', mode => $mode,
    started_time_unix_nano => $started, finished_time_unix_nano => int(time()*1_000_000)*1000,
    service_name => 'observed-plack-session', service_instance_id => $instance, pid => $$,
    perl => {version => "$^V", executable => abs_path($^X), os => $^O,
        archname => $Config::Config{archname}},
    software => {package => 'Plack::Middleware::Session',
        version => $Plack::Middleware::Session::VERSION,
        loaded_module => file_identity($INC{'Plack/Middleware/Session.pm'}),
        state_module => file_identity($INC{'Plack/Session/State.pm'}),
        plack_version => $Plack::VERSION},
    configuration => {mode => $mode, activation => 'fresh-process-start',
        application_module => file_identity($INC{'ObservedPlack.pm'}),
        observer_script => file_identity($0)},
    entropy => {module_version => $Crypt::SysRandom::VERSION,
        loaded_module => file_identity($INC{'Crypt/SysRandom.pm'}),
        backend_function => $entropy_name, probe_bytes => length($entropy_sample),
        device => '/dev/urandom', device_probe_bytes => $device_read,
        device_is_character => $is_character_device ? JSON::PP::true : JSON::PP::false,
        xs_loaded => exists($INC{'Crypt/SysRandom/XS.pm'}) ? JSON::PP::true : JSON::PP::false,
        win32_loaded => exists($INC{'Win32/API.pm'}) ? JSON::PP::true : JSON::PP::false},
    generator_calls => \@generated, requests => \@requests, loaded_modules => \@modules,
};
sysopen my $stream, $output, O_WRONLY | O_CREAT | O_EXCL or die "$output: $!";
print {$stream} JSON::PP->new->canonical->pretty->encode($report);
close $stream or die "$output: $!";
