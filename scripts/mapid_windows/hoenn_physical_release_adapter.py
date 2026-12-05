"""Render a dormant Hoenn physical-start adapter for Windows MapID.

The installer (not this module) owns receipt provenance and runtime activation.
It must independently verify that the authorized hosted Windows proof actually
emitted NATIVE_MARKER in the pinned successful run/job/revision against these
exact *compiled* map bytes. Archive its canonical receipt, pin that receipt's
SHA-256 independently of runtime data, and package receipt plus all assets as one
verified installer transaction. No fixture, compatibility fallback or live save
can generate successful evidence. The receipt itself is not a signature.

Place that same receipt at RECEIPT_PATH relative to Game.exe. Load the returned
Ruby after the MapID regional engine classes/modules, then explicitly call
BlueMapIDHoennPhysicalRelease.bind_verified_release! before title dispatch on
every process start (including Continue, even for a pending save). Require true
before exposing Hoenn's new-game spawn or allowing play on affected mounted
maps. If false, reject this staged installation; don't open or mutate a save.
Code generation alone neither activates nor opens a Windows install.
"""
from hashlib import sha1, sha256
from pathlib import Path
import re

RECEIPT_PATH = "Data/blue-mapid-hoenn-physical-release.txt"
RECEIPT_MARKER = "MAPID_HOENN_PHYSICAL_WINDOWS_RELEASE_V1"
NATIVE_MARKER = "MAPID_HOENN_PHYSICAL_BIRCH_NATIVE_OK"
MOM_BLOB = "e0b2f83cdcd3c95a2160275adece65b8bfebafae"
BALL_SHA256 = "f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220"
PILOT_BLOB = "f8ea2fd812b3e26da053861a256c4ebcc347f94b"
BRIDGE_BLOB = "2ed7bf1fadada658cf29c6d9e7f54ab09d63cec4"
DIGEST_BLOB = "b000e06575f6aeef1b8a21ed9291b5ed57658fbb"
MAP_IDS = (2000, 2001, 2004)
METHODS = (
    "state", "localized", "starter", "clock", "mother", "home_exit_allowed?",
    "home_exit_blocked", "route_birch", "choose_birch_ball", "on_birch_route?",
    "grant_birch_starter", "rescue_birch_battle", "hide_starter_balls",
    "qa6_at_map?", "hoenn_hall_registered?",
)

RECEIPT_FIELDS = (
    ("proof_commit", r"[0-9a-f]{40}"),
    ("proof_run", r"[1-9][0-9]{0,19}"),
    ("proof_job", r"[1-9][0-9]{0,19}"),
    ("proof_marker", NATIVE_MARKER),
    *((f"map_{mid}", r"[0-9a-f]{64}") for mid in MAP_IDS),
    ("mom_git_blob", MOM_BLOB),
    ("ball_sha256", BALL_SHA256),
)
_RECEIPT = re.compile(
    RECEIPT_MARKER + r"\n" + "".join(
        f"{name}=(?P<{name}>{value})\\n" for name, value in RECEIPT_FIELDS
    )
)


def validate_receipt(receipt_bytes, *, expected_receipt_sha256):
    """Fail closed on unpinned, noncanonical or structurally incomplete receipts."""
    if type(receipt_bytes) is not bytes or len(receipt_bytes) > 1024:
        raise ValueError("Hoenn release receipt must be bounded, exact bytes")
    if (type(expected_receipt_sha256) is not str or
            not re.fullmatch(r"[0-9a-f]{64}", expected_receipt_sha256) or
            sha256(receipt_bytes).hexdigest() != expected_receipt_sha256):
        raise ValueError("Hoenn release receipt differs from the independently trusted digest")
    try:
        proof = _RECEIPT.fullmatch(receipt_bytes.decode("ascii"))
    except UnicodeDecodeError:
        proof = None
    if not proof:
        raise ValueError("noncanonical Hoenn Windows release receipt")
    return proof.groupdict()


def _source(root, relative, expected):
    raw = (root / relative).read_bytes()
    for data in (raw, raw.replace(b"\r\n", b"\n")):
        if sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest() == expected:
            return data.decode("utf-8").replace("\r\n", "\n")
    raise ValueError(f"Hoenn provider source differs from reviewed Git blob: {relative}")


def render_provider(root):
    """Emit dormant source definitions, independent of the future build receipt."""
    root = Path(root)
    pilot = _source(root, "scripts/regions/HoennPilot.rb", PILOT_BLOB)
    methods = []
    for name in METHODS:
        parts = re.findall(r"^  def self\." + re.escape(name) + r"(?=[(\n])[^\n]*\n.*?^  end$", pilot, re.M | re.S)
        if len(parts) != 1:
            raise ValueError("non-unique reviewed Hoenn prologue method: " + name)
        methods.append(parts[0])
    bridge = _source(root, "qa/mapid_lab/hoenn_physical_birch_bridge.rb", BRIDGE_BLOB)
    # Keep the actual event/grant/gate code, but omit the former standalone
    # QA receipt binder and its unusable embedded Digest constants.
    start = bridge.index("  def self.bind!(receipt)\n")
    end = bridge.index("  def self.provider_ready?\n", start)
    bridge = (bridge[:start] + bridge[end:]).replace('require "digest"\n', "", 1)
    # Keep the donor bridge pin. The installed map/event identity and gate
    # predicates stay fixed; only Mom's action can be triggered from another
    # adjacent square while facing her, as Essentials allows.
    south_only = "[$game_player.x,$game_player.y,$game_player.direction]==[ex,ey+1,8]"
    if bridge.count(south_only) != 1:
        raise ValueError("reviewed Hoenn home interaction boundary changed")
    bridge = bridge.replace(south_only, """(
          if kind == :mother
            delta = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[$game_player.direction]
            delta && [$game_player.x + delta[0],$game_player.y + delta[1]] == [ex,ey]
          else
            [$game_player.x,$game_player.y,$game_player.direction] == [ex,ey+1,8]
          end
        )""")
    crypto = _source(root, "qa/mapid_lab/hoenn_physical_native_digest.rb", DIGEST_BLOB)
    crypto = crypto.split('\nif $PROGRAM_NAME == __FILE__', 1)[0].replace(
        "BlueMapIDHoennCandidateDigests", "BlueMapIDHoennReleaseDigests")
    return ("\n".join((
        '# Dormant installed-Windows adapter. No observer, save access, or auto-activation.',
        'raise "Hoenn physical bridge already loaded" if defined?(BlueMapIDHoennBirchPhysical)',
        bridge, crypto, _PILOT_PREFIX, *methods, _PILOT_SUFFIX,
    )) + "\n").encode("utf-8")


def render_binder(receipt_bytes, *, expected_receipt_sha256):
    """Emit the pinned postcompile binding definition; never invoke it."""
    proof = validate_receipt(receipt_bytes, expected_receipt_sha256=expected_receipt_sha256)
    map_hashes = ",".join(f'{mid}=>"{proof[f"map_{mid}"]}"' for mid in MAP_IDS)
    return _RELEASE_RUNTIME.replace("__RECEIPT_PATH__", RECEIPT_PATH).replace(
        "__RECEIPT_DIGEST__", expected_receipt_sha256).replace("__MAP_DIGESTS__", map_hashes).encode("utf-8")


def render(root, receipt_bytes, *, expected_receipt_sha256):
    """Return both code fragments as one deterministic, inactive UTF-8 companion."""
    return render_provider(root) + render_binder(receipt_bytes, expected_receipt_sha256=expected_receipt_sha256)


_PILOT_PREFIX = """module BlueMapIDHoennPhysicalRelease
  module Pilot
  STARTERS = [:TREECKO,:TORCHIC,:MUDKIP].freeze
  def self.metadata
    [[2004,25,6].freeze, {7=>2000,8=>2004,12=>2006,101=>2001}.freeze].freeze
  end

  # This narrow provider has no Hoenn League handlers.
  def self.qa8_league_badges?
    false
  end
"""
_PILOT_SUFFIX = """
  private_class_method :grant_birch_starter, :hoenn_hall_registered?
  end
end
"""
_RELEASE_RUNTIME = r"""module BlueMapIDHoennPhysicalRelease
  RECEIPT_PATH = "__RECEIPT_PATH__".freeze
  RECEIPT_SHA256 = "__RECEIPT_DIGEST__".freeze
  MAP_SHA256 = {__MAP_DIGESTS__}.freeze

  def self.ready?
    @ready.equal?(true) && Object.const_defined?(:BlueHoennPilot, false) &&
      Object.const_get(:BlueHoennPilot,false).equal?(Pilot)
  end

  def self.bind_verified_release!
    return true if ready?
    return false unless RUBY_PLATFORM.match?(/mingw|mswin/) &&
      !File.exist?("Data/blue-compile-request.txt") && !File.exist?("Hoenn pilot.json") &&
      !Object.const_defined?(:BlueHoennPilot,false) && !Object.frozen? && defined?(PokemonMapFactory) &&
      !PokemonMapFactory.frozen? && defined?(BlueMapIDLabRegionalStart) &&
      defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:installed?) && BlueRegionTravel.installed?
    return false unless defined?(Pilot) && defined?(BlueMapIDHoennBirchPhysical) &&
      defined?(BlueMapIDHoennReleaseDigests) && BlueMapIDHoennReleaseDigests.self_test!
    # Read no save or player state. All proofs are content identities of
    # immutable build inputs, evaluated before either title or Continue.
    return false unless File.lstat(RECEIPT_PATH).file? && File.size(RECEIPT_PATH) <= 1024 &&
      BlueMapIDHoennReleaseDigests.sha256(File.binread(RECEIPT_PATH)) == RECEIPT_SHA256
    MAP_SHA256.each do |id,digest|
      path = format("Data/Map%03d.rxdata",id)
      return false unless File.lstat(path).file? && BlueMapIDHoennReleaseDigests.sha256(File.binread(path)) == digest
    end
    support = BlueMapIDHoennBirchPhysical
    return false if support.frozen? || Pilot.singleton_class.frozen?
    mom_path, ball_path = "Graphics/Characters/#{support::MOM}.png", "Graphics/Characters/Object_Ball.png"
    return false unless File.lstat(mom_path).file? && File.lstat(ball_path).file?
    mom = File.binread(mom_path)
    return false unless mom.bytesize == 3075 &&
      BlueMapIDHoennReleaseDigests.sha1("blob #{mom.bytesize}\0".b + mom) == support::MOM_BLOB &&
      BlueMapIDHoennReleaseDigests.sha256(File.binread(ball_path)) == support::BALL_DIGEST

    Object.const_set(:BlueHoennPilot,Pilot)
    begin
      unless support.provider_ready?
        Object.send(:remove_const,:BlueHoennPilot)
        return false
      end
      Pilot.singleton_class.prepend(support::ExactGrantRecord)
      PokemonMapFactory.prepend(support::NorthGate)
      support.instance_variable_set(:@bound,true)
      @ready = true
    rescue StandardError
      # An exception here must never cause the installation to proceed.
      Object.send(:remove_const,:BlueHoennPilot) if Object.const_defined?(:BlueHoennPilot,false)
      raise
    end
  rescue SystemCallError
    false
  end
end
"""
