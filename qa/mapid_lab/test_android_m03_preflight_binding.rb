# frozen_string_literal: true
require "tmpdir"
require_relative "android_m03_explicit_save_root"

S = BlueM03ExplicitSaveRoot
N = "a1" * 12

def refused
  yield
  raise "invalid preflight accepted"
rescue BlueM03ExplicitSaveRoot::Refused
  true
end

Dir.mktmpdir do |tmp|
  tmp = File.realpath(tmp)
  root = File.join(tmp, "BlueMapIDM03-#{N}")
  evidence = File.join(root, "M03-Evidence")
  Dir.mkdir(root)
  Dir.mkdir(evidence)
  report = File.join(evidence, "ui-preflight.txt")
  expected = "MAPID_M03_REAL_PATH_OK\nnonce=#{N}\nsave_writes=0\n"
  refused { S.preflight!(root, N) }
  File.binwrite(report, expected)
  raise "valid preflight refused" unless S.preflight!(root, N)
  File.binwrite(report, expected.sub(N, "b1" * 12))
  refused { S.preflight!(root, N) }
  File.binwrite(report, expected.sub("save_writes=0", "save_writes=1"))
  refused { S.preflight!(root, N) }
  File.binwrite(report, expected + "\n")
  refused { S.preflight!(root, N) }
  File.unlink(report)
  target = File.join(tmp, "unowned.txt")
  File.binwrite(target, expected)
  File.symlink(target, report)
  refused { S.preflight!(root, N) }
  raise "unexpected write" unless File.binread(target) == expected
end
puts "MAPID_M03_PREFLIGHT_BINDING_OK missing_wrong_nonce_nonzero_oversize_symlink=refused main_armed=false native=false"
