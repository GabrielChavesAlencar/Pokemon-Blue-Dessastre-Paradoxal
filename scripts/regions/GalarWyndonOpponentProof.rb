# Exact trainer identity guard for the signed Champion Cup catalog.
# This file does not mount contacts, start battles, or implement weather/Dynamax.
require_relative "GalarWyndonFinale"
module BlueGalarWyndonOpponentProof
  STARTER={GROOKEY:0,SCORBUNNY:1,SOBBLE:2}.freeze
  VARIABLE=[:wyndon_semifinal_hop,:wyndon_champion_leon].freeze
  NAMES={
    wyndon_semifinal_marnie:"Marnie",
    wyndon_semifinal_hop:"Hop",
    rose_tower_oleana:"Oleana",
    wyndon_finals_bede:"Bede",
    wyndon_finals_nessa:"Nessa",
    wyndon_finals_bea:"Bea",
    wyndon_finals_allister:"Allister",
    wyndon_finals_raihan:"Raihan",
    energy_plant_rose:"Rose",
    wyndon_champion_leon:"Leon"
  }.transform_values(&:freeze).freeze

  def self.prepare(edition:,owner:,original_starter:,catalog:,battle_attestation:)
    return nil unless [:sword,:shield].include?(edition)&&
      [owner,original_starter,catalog,battle_attestation].all?{|p|p.is_a?(Proc)}
    Guard.new(edition,owner,original_starter,catalog,battle_attestation)
  end

  class Guard
    def initialize(edition,owner,starter,catalog,raw_attest)
      @edition,@owner,@starter,@catalog,@attest=edition,owner,starter,catalog,raw_attest
    end
    def expected(beat)
      id=identity
      return nil unless id
      starter=@starter.call(id)
      return nil unless STARTER.key?(starter)
      role=beat==:finals_variant ? :"wyndon_finals_#{BlueGalarWyndonFinale::EDITION.fetch(@edition)}" :
        BlueGalarWyndonFinale::ROLES[beat]
      return nil unless NAMES.key?(role)&&identity==id
      {role:role,starter:starter,key:[:"BLUE_GALAR_CUP_#{role.to_s.upcase}",NAMES.fetch(role),
        VARIABLE.include?(role) ? STARTER.fetch(starter) : 0].freeze}.freeze
    end
    def valid_win?(beat,report,id)
      return false unless id&&id==identity&&report.is_a?(Hash)&&$game_map&&report[:map]==$game_map.map_id&&
        report.values_at(:owner,:starter,:result,:native_trainer_battle)==[id[2],id[3],1,true]
      rule=expected(beat)
      return false unless rule&&report[:role]==rule[:role]&&report[:catalog_key]==rule[:key]
      template=@catalog.call(rule[:key])
      fighter=report[:native_opponent]
      native=report[:native_battle]
      return false unless defined?(GameData::Trainer)&&template.is_a?(GameData::Trainer)&&template.id==rule[:key]&&
        defined?(NPCTrainer)&&fighter.is_a?(NPCTrainer)&&
        [fighter.trainer_type,fighter.name,fighter.version]==[rule[:key][0],template.name,rule[:key][2]]&&
        defined?(Battle)&&native.is_a?(Battle)&&native.decision==1&&
        Array(native.opponent).length==1&&Array(native.opponent).first.equal?(fighter)&&
        native.respond_to?(:pbSideSize)&&native.pbSideSize(0)==1&&native.pbSideSize(1)==1
      @attest.call(beat,rule,template,native,fighter,report,id)==true&&identity==id&&expected(beat)==rule
    end
    private
    def identity
      id=@owner.call
      return nil unless id.is_a?(Array)&&id.size==4&&id[0]&&id[1]&&
        $PokemonGlobal.equal?(id[0])&&$player.equal?(id[1])&&id[2].is_a?(Integer)&&id[2]==$player.id&&
        id[3].is_a?(Integer)&&id[3].between?(0,0xffff_ffff)
      id.dup.freeze
    end
  end
  private_constant :Guard
end
