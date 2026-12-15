# Entry requirements for DLC main stories. No transport, story flags, or rewards are written here.
module PaldeaExpansionGate
  H=PaldeaTreasureHunt
  A=H::A
  BASE_ENDING="paldea.story.base.ending.v1".freeze
  TEAL_MASK_ENDING="paldea.story.teal_mask.ending.v1".freeze
  BLUEBERRY_ENDING="paldea.story.indigo_disk.ending.v1".freeze

  def self.kitakami_story?(global)
    H.announced?(global)
  end

  def self.base_ending?(global)
    H.announced?(global) && A.current_state(global)[BASE_ENDING]==true
  end

  def self.kitakami_ending?(global)
    kitakami_story?(global) && A.current_state(global)[TEAL_MASK_ENDING]==true
  end

  def self.blueberry_story?(global)
    base_ending?(global) && kitakami_ending?(global)
  end

  def self.blueberry_ending?(global)
    blueberry_story?(global) && A.current_state(global)[BLUEBERRY_ENDING]==true
  end
end
