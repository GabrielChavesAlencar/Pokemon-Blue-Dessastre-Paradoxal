# frozen_string_literal: true
# Static linkage against the exact pinned Decades/Essentials Data hash files.
# No game engine, loader scripts, graphics, player storage or native game runs.
require "json"
require "digest"
require_relative "paldea_league_rosters"

module GameData
  class Species; end
  class Ability; end
  class Move; end
  class Type; end
end

root=File.realpath(ARGV.fetch(0))
schemes={species:GameData::Species,abilities:GameData::Ability,moves:GameData::Move,types:GameData::Type}
banks=schemes.to_h do |section,expected|
  name=File.join(root,"#{section}.dat")
  raise "Data contract may not be a symlink" if File.symlink?(name) || !File.file?(name)
  raw=File.binread(name)
  value=Marshal.load(raw)
  unless value.is_a?(Hash) && value.keys.all? { |key| key.is_a?(Symbol) || key.is_a?(Array) } &&
      value.values.all? { |entry| entry.instance_of?(expected) }
    raise "Unexpected owned donor schema #{section}"
  end
  [section,{rows:value,sha256:Digest::SHA256.hexdigest(raw)}]
end

profiles=PaldeaLeagueRosters
teams=profiles::TEAMS.values+[profiles::ACE.values]
linked=[]
teams.flatten(1).each do |species,level,ability,moves,_gender,tera|
  missing=[]
  missing<<[:species,species] unless banks[:species][:rows].key?(species)
  missing<<[:abilities,ability] unless banks[:abilities][:rows].key?(ability)
  moves.each { |move| missing<<[:moves,move] unless banks[:moves][:rows].key?(move) }
  missing<<[:types,tera] if tera && !banks[:types][:rows].key?(tera)
  raise "Missing #{species} Lv.#{level}: #{missing.inspect}" unless missing.empty?
  linked<<[species,level,ability,moves,tera]
end
profiles::FORMS.each do |role,assigned|
  assigned.each do |i,n|
    species=profiles::TEAMS.fetch(role).fetch(i).first
    ids=banks[:species][:rows]
    raise "Missing form #{species}/#{n}" unless ids.key?([species,n]) || ids.key?("#{species}_#{n}".to_sym)
  end
end
puts JSON.pretty_generate({linked_rows:linked.length,
  unique_move_count:linked.flat_map { |row| row[3] }.uniq.length,
  data_hashes:banks.transform_values { |bank| bank[:sha256] }})
puts "PALDEA_VICTORY_DONOR_IDS_STATIC_OK #{linked.length}"
