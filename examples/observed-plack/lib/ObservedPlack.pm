package ObservedPlack;
use strict;
use warnings;

use Crypt::SysRandom ();
use Digest::SHA qw(sha256_hex);
use JSON::PP ();
use Plack::Middleware::Session;
use Plack::Session::State::Cookie;

# 20 bytes -> 40 hex characters, accepted by the unchanged 0.34 validator.
# The optional reader is a unit-test seam, never selected by application config.
sub secure_generator {
    my ($on_generated, $reader) = @_;
    $reader ||= \&Crypt::SysRandom::random_bytes;
    return sub {
        my $bytes = $reader->(20);  # exceptions propagate; no rand/time/PID fallback
        die "Expected exactly 20 entropy bytes\n"
            unless defined($bytes) && !utf8::is_utf8($bytes) && length($bytes) == 20;
        my $sid = unpack('H*', $bytes);
        $on_generated->(sha256_hex($sid)) if $on_generated;
        return $sid;
    };
}

sub application {
    my ($mode, $on_generated) = @_;
    die "Unknown generator mode\n" unless $mode eq 'baseline' || $mode eq 'workaround';
    my %config = (httponly => 1, samesite => 'Lax');
    $config{sid_generator} = secure_generator($on_generated) if $mode eq 'workaround';
    my $state = Plack::Session::State::Cookie->new(%config);
    my $app = Plack::Middleware::Session->wrap(
        sub {
            my ($env) = @_;
            my $visits = ++$env->{'psgix.session'}->{visits};
            return [200, ['Content-Type' => 'application/json'],
                [JSON::PP->new->encode({visits => $visits})]];
        },
        state => $state,
    );
    return ($app, $state);
}

1;
