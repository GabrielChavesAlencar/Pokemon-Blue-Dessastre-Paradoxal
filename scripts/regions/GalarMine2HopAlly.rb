# Builds a new NPC for every signed Mine 2 Yell attempt, without editing the player's Pokémon.
module BlueGalarMine2HopAlly
  TYPE=:BLUE_GALAR_MINE2_HOP
  ABILITIES={WOOLOO: :RUNAWAY,CORVISQUIRE: :UNNERVE,DRIZZILE: :TORRENT,THWACKEY: :OVERGROW,RABOOT: :BLAZE}.freeze
  VERSIONS={GROOKEY:0,SCORBUNNY:1,SOBBLE:2}.freeze
  def self.bind(owner:,starter_species:,signed_catalog:)
    return nil unless [owner,starter_species,signed_catalog].all?{|p|p.is_a?(Proc)}
    lambda do |who,expected|
      next nil unless who.is_a?(Array)&&who.size==4&&$PokemonGlobal&&$player&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&who[2]==$player.id&&owner.call==who
      starter=starter_species.call(who)
      v=VERSIONS[starter]
      next nil unless v&&expected==BlueGalarMine2YellOpponent.hop_party(starter)
      id=[TYPE,"Hop",v]
      row=GameData::Trainer.try_get(*id)
      next nil unless row&&signed_catalog.call(id.freeze,row)==true&&row.items.empty?
      ally=row.to_trainer
      next nil unless ally.is_a?(NPCTrainer)&&ally.name=="Hop"&&ally.trainer_type==TYPE&&
        ally.id.is_a?(Integer)&&ally.id!=$player.id&&ally.party.map{|p|[p.species,p.level]}==expected&&
        ally.party.all?{|p|p.form==0&&p.able?&&p.owner.id==ally.id}
      next nil unless ($player.party.map(&:object_id)&ally.party.map(&:object_id)).empty?
      # Decades gives these species different default abilities. Correct only
      # the fresh temporary ally instances, never the species or player's party.
      next nil unless ally.party.all?{|p|ABILITIES[p.species]&&p.respond_to?(:ability=)&&p.respond_to?(:ability_id)}
      ally.party.each{|p|p.ability=ABILITIES.fetch(p.species)}
      next nil unless ally.party.all?{|p|p.ability_id==ABILITIES[p.species]}
      ally
    end
  end
end
