# Exact mounted opening must pass a signed Map7011 page-and-terrain verifier
# before stock encounters can use this bootstrap. No automatic hook on load.
module BlueGalarRoute1InstallBoundary
  def self.activate!(map_pin:,art_pin:,grass:,attest_map:,sheet_for:,rng:,spawn_policy:nil,chapter:nil,scope_ready: -> { true })
    return false if @runtime||!defined?(BlueGalarWedgehurstChapter)||
      !attest_map.is_a?(Proc)||!scope_ready.is_a?(Proc)
    chapter ||= BlueGalarWedgehurstChapter.active
    return false unless chapter && chapter.respond_to?(:route1_wild_ready?)
    return false unless [map_pin,art_pin].all?{|pin|pin.is_a?(String)&&pin.match?(/\A[a-f0-9]{64}\z/)}
    map_pin=map_pin.dup.freeze
    art_pin=art_pin.dup.freeze
    ready=->(meta,trainer,pos) {
      scope_ready.call==true && BlueGalarWedgehurstChapter.active.equal?(chapter) &&
        meta.equal?($PokemonGlobal)&&trainer.equal?($player)&&$game_map &&
        $game_map.map_id==7011&&attest_map.call($game_map,map_pin)==true&&
        [$game_player.x,$game_player.y]==pos&&
        chapter.route1_wild_ready?
    }
    owner=-> {
      if $game_player&&$player&&$PokemonGlobal&&ready.call($PokemonGlobal,$player,[$game_player.x,$game_player.y])
        starter=BlueGalarApprovedOpening.starter_receipt
        if starter&&starter[:owner_id]==$player.id&&starter[:personal_id].is_a?(Integer)
          [$PokemonGlobal,$player,$player.id,starter[:personal_id]].freeze
        end
      end
    }
    spawn_policy ||= BlueGalarRoute1VisiblePopulation.build(grass) if defined?(BlueGalarRoute1VisiblePopulation)
    return false unless spawn_policy.is_a?(Proc)
    runtime=nil
    source=BlueGalarRoute1EncounterSource.bind(art_sha:art_pin,grass:grass,owner:owner,
      ready:->(meta,trainer,proof){proof==owner.call && meta.equal?(proof[0]) && trainer.equal?(proof[1])},
      authenticate:->(phase,receipt,proof,pin,map){
        pin==art_pin&&map.equal?($game_map)&&proof==owner.call&&
          runtime&.authentic_source_receipt?(phase,receipt)==true
      },
      terrain:->(map,xy){map.terrain_tag(*xy)&.id})
    return false unless source
    runtime=BlueGalarRoute1VisibleRuntime.bind(source:source,owner:owner,spawn_policy:spawn_policy,
      sheet_for:sheet_for,rng:rng)
    return false unless runtime
    binding=BlueGalarRoute1EncounterNativeBinding
    return false unless binding.configure!(pin:map_pin,verify_map:attest_map,owner_ready:ready,visible:runtime)
    return false unless binding.install!
    @runtime=runtime
    true
  end
end
