use strict;
use warnings;
use Test::More;
use HTTP::Request::Common qw(GET);
use JSON::PP ();
use ObservedPlack;
use Plack::Test ();

is($Plack::Middleware::Session::VERSION, '0.36', 'exact fixed release loaded');
my @sizes;
{
    no warnings 'redefine';
    local *Crypt::SysRandom::random_bytes = sub { push @sizes, $_[0]; return "\x80" x $_[0] };
    my ($app) = ObservedPlack::application('baseline');
    my $client = Plack::Test->create($app, backend => 'MockHTTP');
    my $res = $client->request(GET('http://localhost/session'));
    is($res->code, 200, 'new default creates a session');
    my ($sid) = $res->header('Set-Cookie') =~ /plack_session=([0-9a-f]+);/;
    is($sid, '80' x 20, 'default cookie contains the system-random bytes');
    is_deeply(\@sizes, [20], 'default requests exactly 20 bytes from Crypt::SysRandom');
    my $again = GET('http://localhost/session');
    $again->header('Cookie' => "plack_session=$sid");
    my $resumed = $client->request($again);
    is(JSON::PP->new->decode($resumed->content)->{visits}, 2, 'cookie round trip remains compatible');
    is_deeply(\@sizes, [20], 'resuming a session does not generate another ID');
}
{
    no warnings 'redefine';
    local *Crypt::SysRandom::random_bytes = sub { die "Injected default entropy failure\n" };
    my ($app) = ObservedPlack::application('baseline');
    my $client = Plack::Test->create($app, backend => 'MockHTTP');
    my $response;
    my $completed = eval { $response = $client->request(GET('http://localhost/session')); 1 };
    ok(!$completed || $response->code >= 500, 'default entropy error prevents a successful session');
    ok(!$response || !defined($response->header('Set-Cookie')), 'default has no weak fallback cookie');
}
done_testing;
