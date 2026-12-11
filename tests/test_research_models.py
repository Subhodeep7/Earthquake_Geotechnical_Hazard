import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import unittest
import numpy as np
import torch
from research_models import TrainTransform,SmallNet,local_edges,normalized_adjacency

class ResearchModelTests(unittest.TestCase):
    def test_transform_uses_training_statistics_only(self):
        tr=TrainTransform().fit(np.array([[1.,np.nan],[3.,4.]]))
        before=tr.state();tr.transform(np.array([[100000.,-999.]]))
        self.assertEqual(before,tr.state())
        np.testing.assert_allclose(tr.transform(np.array([[np.nan,np.nan]])),[[0,0]])

    def test_partition_edges_cannot_retain_test_node(self):
        edges=np.array([[0,1,1,2,2,3],[1,0,2,1,3,2]])
        np.testing.assert_array_equal(local_edges(edges,np.array([0,1]),4),np.array([[0,1],[1,0]]))

    def test_identity_graph_matches_mlp_with_same_parameters(self):
        torch.manual_seed(4);m=SmallNet(3,4,0,False);g=SmallNet(3,4,0,True);g.load_state_dict(m.state_dict())
        x=torch.randn(5,3);adj=normalized_adjacency(np.empty((2,0),dtype='int64'),5)
        torch.testing.assert_close(m(x),g(x,adj))

    def test_graph_permutation_equivariance(self):
        torch.manual_seed(5);g=SmallNet(3,4,0,True);x=torch.randn(4,3)
        e=np.array([[0,1,1,2,2,3],[1,0,2,1,3,2]]);p=np.array([2,0,3,1]);inv=np.argsort(p)
        a=g(x,normalized_adjacency(e,4));b=g(x[p],normalized_adjacency(inv[e],4))
        torch.testing.assert_close(a[p],b)

if __name__=='__main__':unittest.main()
