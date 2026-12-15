# Only called by the isolated map events; no automatic scene credit.
module PaldeaOpeningIntroCue
  def self.run(id,event,phase)
    result=PaldeaOpeningIntro.advance(global:$PokemonGlobal,map:$game_map,id:id,event:event,phase:phase,
                                       display: ->(line) { pbMessage(line) })
    if result==:earlier_scene_required
      text=phase==:gear ? "Fale com sua mãe primeiro." : "Volte para casa e pegue a mochila e o chapéu."
      pbMessage(text)
    end
    result
  end
end
