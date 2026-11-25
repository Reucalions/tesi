use strict;
use warnings;
use Test::More;
use Digest::SHA qw(sha256_hex);
use HTTP::Request::Common qw(GET);
use ObservedPlack;
use Plack::Test ();

my (@calls, $requested);
my $generator = ObservedPlack::secure_generator(sub { push @calls, $_[0] }, sub {
    $requested = $_[0]; return "\x80" x 20;
});
my $sid = $generator->();
is($requested, 20, 'requests 20 raw bytes');
is($sid, '80' x 20, 'hex encoding retains every input byte');
is_deeply(\@calls, [sha256_hex($sid)], 'observer records only the generated SID hash');
my (undef, $state) = ObservedPlack::application('workaround');
ok($state->validate_session_id($sid), 'unchanged 0.34 validator accepts the encoded SID');

for my $fault ('exception', 'undefined', 'empty', 'short', 'long', 'unicode') {
    my $invoked = 0;
    my $bad = ObservedPlack::secure_generator(sub { $invoked++ }, sub {
        die "Entropy unavailable\n" if $fault eq 'exception';
        return undef if $fault eq 'undefined';
        return '' if $fault eq 'empty';
        return 'a' x 19 if $fault eq 'short';
        return 'a' x 21 if $fault eq 'long';
        my $s = 'a' x 20; utf8::upgrade($s); return $s;
    });
    my $ok = eval { $bad->(); 1 };
    ok(!$ok && length($@), "$fault entropy fails closed");
    is($invoked, 0, "$fault never produces a successful generation event");
}
my $ok = eval { ObservedPlack::application('unknown'); 1 };
ok(!$ok, 'unknown configuration is rejected');
{
    no warnings 'redefine';
    local *Crypt::SysRandom::random_bytes = sub { die "Injected entropy failure\n" };
    my ($app) = ObservedPlack::application('workaround');
    my $client = Plack::Test->create($app, backend => 'MockHTTP');
    my $response;
    my $completed = eval { $response = $client->request(GET('http://localhost/session')); 1 };
    ok(!$completed || $response->code >= 500, 'entropy failure prevents a successful session request');
    ok(!$response || !defined($response->header('Set-Cookie')), 'no session cookie on entropy failure');
}
done_testing;
