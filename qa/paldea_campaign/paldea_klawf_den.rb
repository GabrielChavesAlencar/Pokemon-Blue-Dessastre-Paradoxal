# The sole approved Sweet Herba Mystica chamber opens after both owned Klawf fights.
module PaldeaKlawfDen
  K=PaldeaKlawfTrial
  N=PaldeaKlawfNative
  OWNER={enter:"Paldea: mouth of Klawf's den [QA]",leave:"Paldea: return from Klawf's den [QA]"}.freeze

  def self.guard?(id,event,side,x,y)
    return false unless OWNER.key?(side) && K.herba_access?($PokemonGlobal) &&
      $game_map&.map_id==K::MAP && K::F.owner?($game_map,event,id,OWNER.fetch(side))
    [$game_player.x,$game_player.y]==[x,y]
  end

  def self.share?(dragon,item)
    return false unless item==:SWEET_HERBA_MYSTICA && [:KORAIDON,:MIRAIDON].include?(dragon)
    name=dragon==:KORAIDON ? "Koraidon" : "Miraidon"
    if pbMessage("Arven preparou um sanduíche com a Herba Mystica Doce. Quer compartilhar com #{name}?",
                 ["Compartilhar","Agora não"],2)==0
      pbMessage("Arven: Você achou a primeira Herba Mystica. É só o começo da nossa busca!")
      pbMessage("#{name} comeu o sanduíche e recuperou parte da força.")
      true
    else
      false
    end
  end

  def self.meal(id,event,x,y)
    return unless [$game_player.x,$game_player.y]==[x,y]
    K.on_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step: :meal,
              battle:->(*) { false },feed:method(:share?),reset:-> {},edition:N.edition($PokemonGlobal))
  end
end
