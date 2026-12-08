"""Generate Hoenn only for a distinct manual Android verification copy.

The compiler manifest is not gameplay evidence. This staged private binder
cannot be used by the stable profile or with a Windows release receipt.
"""
import hashlib
import json
from pathlib import Path
import re
import zlib

from scripts.mapid_windows.hoenn_physical_release_adapter import render_provider
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

PREFIX="BlueMapID-Android-Verify-"
STAMP="Data/blue-mapid-hoenn-android-candidate.json"
PROVIDER="Data/blue-mapid-hoenn-android-candidate.rb"
CHANNEL="android-mapid-hoenn-manual-candidate"
READY="Data/blue-mapid-android-manual-candidate-ready.json"
FIXED = {
    "Data/Map2000.rxdata", "Data/Map2001.rxdata", "Data/Map2004.rxdata",
    "Data/MapInfos.rxdata", "Data/PluginScripts.rxdata", "Data/map_metadata.dat",
    "Data/map_connections.dat", "Graphics/Characters/NPC_RSE_Mom.png",
    "Graphics/Characters/Object_Ball.png", "mkxp.json",
}
TOKEN = re.compile(r"[0-9a-f]{32}\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")


def trusted_stamp(nonce, scope_digest, output_digest, files):
    if type(nonce) is not str or not TOKEN.fullmatch(nonce):
        raise ValueError("invalid manual verification nonce")
    if not all(type(x) is str and HEX.fullmatch(x) for x in (scope_digest,output_digest)):
        raise ValueError("invalid own source/compiled digest")
    if set(files) != FIXED or not all(type(x) is str and HEX.fullmatch(x) for x in files.values()):
        raise ValueError("manual candidate requires exact compiled assets")
    doc={"schema":1,"channel":CHANNEL,"nonce":nonce,"scope_digest":scope_digest,
         "output_digest":output_digest,"files":files,"manual_play_verified":False}
    return (json.dumps(doc,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")


def render_manual_candidate(root, stamp, expected_sha256):
    if type(stamp) is not bytes or len(stamp)>4096 or hashlib.sha256(stamp).hexdigest()!=expected_sha256:
        raise ValueError("untrusted candidate seal")
    d=json.loads(stamp)
    exact=trusted_stamp(d["nonce"],d["scope_digest"],d["output_digest"],d["files"])
    if exact!=stamp:
        raise ValueError("candidate is not the owned manual scope")
    rows=",\n".join("    "+json.dumps(k)+"=>"+json.dumps(v) for k,v in sorted(d["files"].items()))
    bridge=render_provider(root)
    marker=(json.dumps({"schema":1,"nonce":d["nonce"],"scope_digest":d["scope_digest"]},
                       sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
    return bridge+_RUBY.replace("__FOLDER__",PREFIX+d["nonce"]).replace("__DIGEST__",expected_sha256).replace(
        "__READY_DIGEST__",hashlib.sha256(marker).hexdigest()).replace("__FILES__",rows).encode("utf-8")


def with_manual_boot(raw):
    m=Marshal(raw)
    scripts=m.read()
    main=[r for r in scripts if r[1]==b"Main"]
    if m.i!=len(raw) or len(main)!=1:
        raise ValueError("unexpected ordinary archive")
    source=zlib.decompress(main[0][2]).decode("utf-8")
    anchor="    Game.set_up_system"
    if source.count(anchor)!=1 or any(s in source for s in ("MOBILE_MAPID_ISOLATED_COMPILE","BlueMapIDHoennPhysicalRelease","BlueMapIDHoennAndroidCandidate")):
        raise ValueError("manual candidate requires the ordinary unmodified boot boundary")
    boot="\n"+(
        '    load "'+PROVIDER+'"\n'
        '    unless BlueMapIDHoennPhysicalRelease.bind_android_candidate!\n'
        '      raise "MapID Android: perfil de teste de Hoenn não corresponde a esta montagem."\n'
        '    end\n'
        '    BlueMapIDLabRegionalStart.enable_opening_music!'
    )
    main[0][2]=RubyString(zlib.compress(source.replace(anchor,anchor+boot).encode("utf-8")))
    return b"\x04\x08"+dump(scripts)


_RUBY=r'''
# Only this separate, hash-bound manual verification copy may start Hoenn.
module BlueMapIDHoennPhysicalRelease
  ANDROID_CANDIDATE_ONLY = true
  FOLDER = "__FOLDER__".freeze
  DOWNLOAD = "/storage/emulated/0/Download".freeze
  READY = "Data/blue-mapid-android-manual-candidate-ready.json".freeze
  STAMP = "Data/blue-mapid-hoenn-android-candidate.json".freeze
  STAMP_SHA256 = "__DIGEST__".freeze
  FILES = {
__FILES__
  }.freeze

  def self.ready?
    @android_candidate_ready.equal?(true) && Object.const_defined?(:BlueHoennPilot,false) &&
      Object.const_get(:BlueHoennPilot,false).equal?(Pilot)
  end

  def self.checked_file?(path,sha)
    !File.symlink?(path) && File.lstat(path).file? &&
      File.size(path)>0 && File.size(path)<=128*1024*1024 &&
      BlueMapIDHoennReleaseDigests.sha256(File.binread(path))==sha
  end

  def self.owned_directory?
    return false unless FOLDER.match?(/\ABlueMapID-Android-Verify-[0-9a-f]{32}\z/)
    candidate=File.join(DOWNLOAD,FOLDER)
    return false if File.symlink?(candidate) || !File.lstat(candidate).directory?
    ["Data", READY, STAMP].all? do |relative|
      absolute=File.join(candidate,relative)
      !File.symlink?(relative) && !File.symlink?(absolute) &&
        File.realpath(relative)==File.realpath(absolute) && File.identical?(relative,absolute)
    end
  rescue SystemCallError, ArgumentError
    false
  end

  def self.bind_android_candidate!
    return true if ready?
    return false unless RUBY_PLATFORM.match?(/(?:^|-)linux-android(?:-|$)/) &&
      owned_directory? &&
      !File.exist?("Data/blue-compile-request.txt") &&
      !File.exist?("Data/blue-mapid-android-integrated-build-request.txt") &&
      !File.exist?("Hoenn pilot.json") &&
      !Object.const_defined?(:BlueHoennPilot,false) && !Object.frozen? &&
      defined?(PokemonMapFactory) && !PokemonMapFactory.frozen? &&
      defined?(BlueMapIDLabRegionalStart) && defined?(BlueRegionTravel) &&
      BlueRegionTravel.respond_to?(:installed?) && BlueRegionTravel.installed?
    return false unless defined?(Pilot) && defined?(BlueMapIDHoennBirchPhysical) &&
      defined?(BlueMapIDHoennReleaseDigests) && BlueMapIDHoennReleaseDigests.self_test!
    return false unless checked_file?(READY,"__READY_DIGEST__") &&
      checked_file?(STAMP,STAMP_SHA256) && FILES.all? { |path,digest| checked_file?(path,digest) }
    support=BlueMapIDHoennBirchPhysical
    return false if support.frozen? || Pilot.singleton_class.frozen?
    mom=File.binread("Graphics/Characters/#{support::MOM}.png")
    return false unless mom.bytesize==3075 &&
      BlueMapIDHoennReleaseDigests.sha1("blob #{mom.bytesize}\0".b+mom)==support::MOM_BLOB &&
      FILES.fetch("Graphics/Characters/Object_Ball.png")==support::BALL_DIGEST
    Object.const_set(:BlueHoennPilot,Pilot)
    begin
      unless support.provider_ready?
        Object.send(:remove_const,:BlueHoennPilot)
        return false
      end
      Pilot.singleton_class.prepend(support::ExactGrantRecord)
      PokemonMapFactory.prepend(support::NorthGate)
      support.instance_variable_set(:@bound,true)
      @android_candidate_ready=true
    rescue StandardError
      Object.send(:remove_const,:BlueHoennPilot) if Object.const_defined?(:BlueHoennPilot,false)
      raise
    end
  rescue SystemCallError
    false
  end
end
'''
