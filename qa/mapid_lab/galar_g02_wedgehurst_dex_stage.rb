# frozen_string_literal: true
# Numberless campaign preflight; writes results only in runner-owned scratch.
require "digest"
require "json"
require "fileutils"
require "pathname"

def ensure_ok(ok,message)
  raise message unless ok
end

base,proof_dir=ARGV.map { |p| Pathname(p) }
ensure_ok(ARGV.size==2 && base.directory? && !proof_dir.exist? &&
          proof_dir.parent.directory? && proof_dir.parent.realpath.to_s==ENV.fetch("RUNNER_TEMP"),
          "require a fresh Actions scratch directory")
input={
  "PBS/regional_dexes.txt"=>"c1a2fbebcd3e412965ed5f9385c59f2bad089e4e",
  "PBS/pokemon.txt"=>"039f1ec8e19aa0cd3328793ffeaf83a68ca9baef",
  "Data/regional_dexes.dat"=>"0ae0c09ed12ffaacb6485e2d650036e9545d709c"
}.to_h do |path,sha|
  f=base/path
  ensure_ok(f.file? && !f.symlink? && f.realpath.to_s.start_with?(base.realpath.to_s+"/"),"not a stock input")
  raw=f.binread
  ensure_ok(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)==sha,"stock input changed: #{path}")
  [path,raw]
end
recipe=JSON.parse(File.read(File.join(__dir__,"galar_base_dex_species.json"),encoding:"UTF-8"))
wanted=recipe.fetch("rows")
ensure_ok(recipe["schema"]=="mapid-galar-base-dex-species-v1" &&
          recipe.dig("source","commit")=="8ad646541e6b13fd4a51734ea7444bfd4da224be" &&
          recipe.dig("source","pokedex_id")==27 &&
          wanted.size==400 && wanted.map(&:first)==(1..400).to_a &&
          wanted.map { |r| r[1] }.uniq.length==400 &&
          wanted.all?{|r|r.size==3 && r[1].is_a?(Integer) && r[1]>0 && r[2].match?(/\A[A-Z0-9]+\z/)},
          "invalid version-pinned Galar dex list")
species=input.fetch("PBS/pokemon.txt").scan(/^\[([A-Z0-9_]+)\][ \t]*\r?$/).flatten
ids=wanted.map(&:last)
ensure_ok(ids.uniq.size==400 && (ids-species).empty? &&
          %w[CATERPIE GRUBBIN HOOTHOOT SKWOVET BLIPBUG ROOKIDEE WOOLOO NICKIT].all? { |x| ids.include?(x) } &&
          ids.values_at(0,12,15,18,397,398,399)==%w[GROOKEY CATERPIE GRUBBIN HOOTHOOT ZACIAN ZAMAZENTA ETERNATUS],
          "missing resident species or wrong regional order")
pbs=input.fetch("PBS/regional_dexes.txt")
raw=input.fetch("Data/regional_dexes.dat")
old=Marshal.load(raw)
ensure_ok(old.is_a?(Array) && old.length==35 && old.all?{|x|x.is_a?(Array)&&x.all?{|y|y.is_a?(Symbol)}} &&
          pbs.scan(/^\[(\d+)\]/).flatten.map(&:to_i)==(0..34).to_a &&
          !old[31].include?(:CATERPIE) && !old[31].include?(:GRUBBIN) && !old[31].include?(:HOOTHOOT),
          "previous installed dex contract differs; never pick a slot by name")
candidate=old+[ids.map(&:to_sym)]
serialized=Marshal.dump(candidate)
back=Marshal.load(serialized)
ensure_ok(back[0...35]==old && back[35].map(&:to_s)==ids,"legacy dex changed")
summary={"schema"=>"mapid-galar-g02-new-dex-stage-v1","mode"=>"detached_native_format",
         "source_commit"=>recipe.fetch("source").fetch("commit"),"legacy_slot"=>31,
         "legacy_slot_species"=>old[31].size,"legacy_count"=>35,"new_slot_candidate"=>35,
         "ordered_count"=>400,"list_sha256"=>Digest::SHA256.hexdigest(ids.join("\n")+"\n"),
         "compiled_candidate_sha256"=>Digest::SHA256.hexdigest(serialized),"legacy_preserved"=>true,
         "allocated"=>false,"native_game"=>false,"dex_unlocked"=>false,"installer"=>false}
proof_dir.mkdir
(proof_dir/"regional_dexes.candidate.dat").binwrite(serialized)
(proof_dir/"receipt.json").write(JSON.pretty_generate(summary)+"\n")
puts "MAPID_GALAR_G02_SWSH_400_DEX_STAGE_OK old=35 candidate=35 species=400 untouched=true"
